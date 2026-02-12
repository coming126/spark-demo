import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import mean_squared_error, r2_score
import xgboost as xgb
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


def train_model_with_xgboost(X, y):
    y_log = np.log1p(y)
    X_train, X_test, y_train, y_test = train_test_split(X, y_log, test_size=0.3, random_state=42)
    xgb_params = {
        'eta': 0.01,
        'max_depth': 6,
        'subsample': 0.9,
        'colsample_bytree': 0.9,
        'objective': 'reg:squarederror',
        'eval_metric': 'rmse',
        'seed': 99,
        'verbosity': 0,
        'reg_alpha': 1,  # L1正则化
        'reg_lambda': 1,  # L2正则化
        'min_child_weight': 3  # 叶子节点最小样本权重和
    }

    d_train = xgb.DMatrix(X_train, y_train)
    d_test = xgb.DMatrix(X_test, y_test)

    print("开始5折交叉验证")
    cv_start = time.time()
    cv_results = xgb.cv(
        xgb_params,
        d_train,
        num_boost_round=2000,
        nfold=5,
        early_stopping_rounds=100,
        verbose_eval=100,
        seed=42
    )
    best_iteration = cv_results.shape[0]
    print(f"交叉验证完成，最佳迭代次数: {best_iteration}")
    print(f"交叉验证耗时: {time.time() - cv_start:.2f}秒")
    print(f"交叉验证RMSE: {cv_results['test-rmse-mean'].iloc[-1]:.4f}")

    watchlist = [(d_train, 'train'), (d_test, 'test')]
    model = xgb.train(
        xgb_params,
        d_train,
        num_boost_round=best_iteration,
        evals=watchlist,
        verbose_eval=100
    )

    y_train_pred_log = model.predict(d_train)
    y_pred_log = model.predict(d_test)

    y_train_pred = np.expm1(y_train_pred_log)
    y_pred = np.expm1(y_pred_log)
    y_test_original = np.expm1(y_test)
    y_train_original = np.expm1(y_train)

    r2 = r2_score(y_train_original, y_train_pred)
    rmse = np.sqrt(mean_squared_error(y_test_original, y_pred))
    print(f"\n模型R²分数：{r2 * 100:.2f}%")
    print(f"测试集RMSE：{rmse:.2f}")

    return model, X_train, X_test, y_train, y_test, y_test_original, y_pred, best_iteration, y_log

def plot_training_error(model, X_train, X_test, y_train, y_test, best_iteration):
    d_test = xgb.DMatrix(X_test)
    d_train = xgb.DMatrix(X_train)

    train_score = np.zeros((best_iteration,), dtype=np.float64)
    test_score = np.zeros((best_iteration,), dtype=np.float64)

    for i in range(best_iteration):
        y_train_pred = model.predict(d_train, iteration_range=(0, i + 1))
        y_test_pred = model.predict(d_test, iteration_range=(0, i + 1))
        train_score[i] = mean_squared_error(y_train, y_train_pred)
        test_score[i] = mean_squared_error(y_test, y_test_pred)

    plt.figure(figsize=(12, 6))
    plt.subplot(1, 2, 1)
    plt.title('偏差曲线')
    plt.plot(np.arange(best_iteration) + 1, train_score, 'b-',
             label='训练集误差')
    plt.plot(np.arange(best_iteration) + 1, test_score, 'r-',
             label='测试集误差')
    plt.axvline(x=best_iteration, color='gray', linestyle='--', label='最佳迭代次数')
    plt.legend(loc='upper right')
    plt.xlabel('迭代次数')
    plt.ylabel('均方误差 (MSE)')

def plot_feature_importance(model, selected_features):
    feature_importance = model.get_score(importance_type='gain')
    feature_names = list(feature_importance.keys())
    importance_values = list(feature_importance.values())

    plt.subplot(1, 2, 2)
    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False

    sorted_idx = np.argsort(importance_values)
    pos = np.arange(len(sorted_idx)) + .5

    plt.barh(pos, np.array(importance_values)[sorted_idx], align='center')
    plt.yticks(pos, np.array(feature_names)[sorted_idx])
    plt.xlabel('Relative Importance (Gain)')
    plt.title('XGBoost 特征重要性')
    plt.tight_layout()
    plt.savefig('feature_importance2.png', dpi=150)

def plot_prediction_vs_actual(y_pred, y_test, title='xgboost模型-预测薪资与实际薪资对比'):
    plt.figure(figsize=(10, 6))
    plt.plot(y_pred[:100], label='预测值')
    plt.plot(y_test[:100].to_numpy(), label='实际值')
    plt.legend()
    plt.title(title)
    plt.xlabel('样本')
    plt.ylabel('薪资')
    plt.savefig('prediction_vs_actual2.png', dpi=150)


def main():
    X, y, label_encoders, selected_features = load_and_preprocess_data('job_data.csv')
    model, X_train, X_test, y_train, y_test, y_test_original, y_pred, best_iteration, y_log = train_model_with_xgboost(X, y)
    plot_training_error(model, X_train, X_test, y_train, y_test, best_iteration)
    plot_feature_importance(model, selected_features)
    plot_prediction_vs_actual(y_pred, y_test_original)
    joblib.dump(model, 'salary_xgboost.pkl')
    joblib.dump(label_encoders, 'xgboost_label_encoders.pkl')
    joblib.dump(selected_features, "xgboost_selected_features.pkl")
    print("\n模型及图表已保存")


if __name__ == "__main__":
    main()