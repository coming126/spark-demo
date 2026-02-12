import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import mean_squared_error, r2_score
import lightgbm as lgb
import joblib
import time

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

def load_and_preprocess_data(file_path):
    df = pd.read_csv(file_path)
    df['avgSalary'] = (df['minSalary'] + df['maxSalary']) / 2
    Q1 = df['avgSalary'].quantile(0.25)
    Q3 = df['avgSalary'].quantile(0.75)
    IQR = Q3 - Q1
    df = df[(df['avgSalary'] >= Q1 - 1.5 * IQR) & (df['avgSalary'] <= Q3 + 1.5 * IQR)].reset_index(drop=True)
    selected_features = ['workExperience', 'education', 'companyPeople', 'city', 'title','totalTag']
    X = df[selected_features].copy()
    y = df['avgSalary']

    label_encoders = {}
    for col in X.columns:
        if X[col].dtype == 'object':
            le = LabelEncoder()
            X[col] = le.fit_transform(X[col])
            label_encoders[col] = le

    return X, y, label_encoders, selected_features

def train_model_with_lightgbm(X, y):
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)

    lgb_params = {
        'objective': 'regression',
        'metric': 'rmse',
        'learning_rate': 0.01,
        'max_depth': 5,
        'num_leaves': 31,
        'subsample': 0.8,
        'colsample_bytree': 0.8,
        'min_child_samples': 10,
        'reg_alpha': 0.1,
        'reg_lambda': 0.1,
        'verbose': -1,
        'seed': 42
    }

    lgb_train = lgb.Dataset(X_train, y_train, free_raw_data=False)
    lgb_test = lgb.Dataset(X_test, y_test, reference=lgb_train, free_raw_data=False)

    best_iteration = 0
    best_rmse = float('inf')
    early_stopping_rounds = 100
    no_improvement = 0
    start_time = time.time()

    train_errors = []
    test_errors = []

    model = None
    for i in range(1, 2001):
        if model is None:
            model = lgb.train(
                lgb_params,
                lgb_train,
                num_boost_round=1,
                valid_sets=[lgb_train, lgb_test],
                callbacks=[]
            )
        else:
            model = lgb.train(
                lgb_params,
                lgb_train,
                num_boost_round=1,
                init_model=model,
                valid_sets=[lgb_train, lgb_test],
                callbacks=[]
            )

        train_pred = model.predict(X_train)
        test_pred = model.predict(X_test)

        train_rmse = np.sqrt(mean_squared_error(y_train, train_pred))
        test_rmse = np.sqrt(mean_squared_error(y_test, test_pred))

        train_errors.append(train_rmse)
        test_errors.append(test_rmse)

        if test_rmse < best_rmse:
            best_rmse = test_rmse
            best_iteration = i
            no_improvement = 0
        else:
            no_improvement += 1
            if no_improvement >= early_stopping_rounds:
                print(f"早停触发！最佳迭代次数: {best_iteration}")
                break

        if i % 100 == 0:
            print(f"迭代 {i}: 训练RMSE={train_rmse:.4f}, 测试RMSE={test_rmse:.4f}")

    print(f"训练完成，耗时: {time.time() - start_time:.2f}秒")

    y_pred = model.predict(X_test)
    r2 = r2_score(y_train, model.predict(X_train))
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))

    print(f"模型R²分数：{r2 * 100:.2f}%")
    print(f"测试集RMSE：{rmse:.2f}")

    return model, X_train, X_test, y_train, y_test, train_errors, test_errors, best_iteration


def plot_training_error(train_errors, test_errors, best_iteration):
    plt.figure(figsize=(12, 6))
    plt.subplot(1, 2, 1)
    plt.title('偏差曲线')
    plt.plot(np.arange(1, len(train_errors) + 1), train_errors, 'b-',
             label='训练集误差')
    plt.plot(np.arange(1, len(test_errors) + 1), test_errors, 'r-',
             label='测试集误差')
    plt.axvline(x=best_iteration, color='gray', linestyle='--', label='最佳迭代次数')
    plt.legend(loc='upper right')
    plt.xlabel('迭代次数')
    plt.ylabel('均方误差 (MSE)')


def plot_feature_importance(model, selected_features):
    feature_importance = model.feature_importance(importance_type='gain')

    feature_names = {f'f{i}': name for i, name in enumerate(selected_features)}
    importance_mapped = {feature_names.get(f'f{i}', f'f{i}'): importance for i, importance in
                         enumerate(feature_importance)}

    plt.subplot(1, 2, 2)
    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False

    sorted_importance = sorted(importance_mapped.items(), key=lambda x: x[1])
    y_pos = np.arange(len(sorted_importance))

    plt.barh(y_pos, [x[1] for x in sorted_importance], align='center')
    plt.yticks(y_pos, [x[0] for x in sorted_importance])
    plt.xlabel('重要性')
    plt.title('lightgbm特征重要性')
    plt.tight_layout()


def plot_prediction_vs_actual(y_pred, y_test):
    plt.figure(figsize=(10, 6))
    plt.plot(y_pred[:50], label='预测值')
    plt.plot(y_test[:50].values, label='实际值')
    plt.legend()
    plt.title('lightGBM预测值 vs 实际值')
    plt.xlabel('样本')
    plt.ylabel('薪资')
    plt.tight_layout()


def main():
    X, y, label_encoders, selected_features = load_and_preprocess_data('job_data.csv')
    model, X_train, X_test, y_train, y_test, train_errors, test_errors, best_iteration = train_model_with_lightgbm(X, y)

    plot_training_error(train_errors, test_errors, best_iteration)
    plot_feature_importance(model, selected_features)
    plt.savefig('feature_importance3.png', dpi=150)

    y_pred = model.predict(X_test)
    plot_prediction_vs_actual(y_pred, y_test)
    plt.savefig('prediction_vs_actual3.png', dpi=150)

    joblib.dump(model, 'salary_lightgbm.pkl')
    joblib.dump(label_encoders, 'lightgbm_label_encoders.pkl')
    joblib.dump(selected_features, "lightgbm_selected_features.pkl")

if __name__ == "__main__":
    main()