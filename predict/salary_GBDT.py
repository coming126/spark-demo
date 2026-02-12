import pandas as pd
import numpy as np
import matplotlib

matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_squared_error, r2_score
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

def train_model(X, y):
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)

    model = GradientBoostingRegressor(
        n_estimators=2000,
        learning_rate=0.01,
        max_depth=5,
        min_samples_split=10,
        min_samples_leaf=5,
        subsample=0.8,
        max_features='sqrt',
        random_state=42,
        verbose=0,
        warm_start=True,
        n_iter_no_change=30,
        validation_fraction=0.1,
        tol=1e-4
    )
    start_time = time.time()


    model.fit(X_train, y_train)

    elapsed_time = time.time() - start_time
    print(f"训练完成，耗时: {elapsed_time:.2f}秒")

    best_iteration = model.n_estimators_
    print(f"最佳迭代次数: {best_iteration}")

    y_pred = model.predict(X_test)
    r2 = r2_score(y_train, model.predict(X_train))
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))

    print(f"模型R²分数：{r2 * 100:.2f}%")
    print(f"测试集RMSE：{rmse:.2f}")

    return model, X_train, X_test, y_train, y_test, best_iteration

def plot_training_error(model, X_train, X_test, y_train, y_test, best_iteration):
    plt.figure(figsize=(12, 6))
    plt.subplot(1, 2, 1)
    plt.title('偏差曲线')

    train_scores = []
    test_scores = []

    for y_train_pred in model.staged_predict(X_train):
        train_scores.append(mean_squared_error(y_train, y_train_pred))

    for y_test_pred in model.staged_predict(X_test):
        test_scores.append(mean_squared_error(y_test, y_test_pred))

    plt.plot(np.arange(1, len(train_scores) + 1), train_scores, 'b-',
             label='训练集误差')
    plt.plot(np.arange(1, len(test_scores) + 1), test_scores, 'r-',
             label='测试集误差')
    plt.axvline(x=best_iteration, color='gray', linestyle='--', label='最佳迭代次数')
    plt.legend(loc='upper right')
    plt.xlabel('迭代次数')
    plt.ylabel('均方误差 (MSE)')


def plot_feature_importance(model, selected_features):
    feature_importance = model.feature_importances_
    feature_importance = 100.0 * (feature_importance / feature_importance.max())
    sorted_idx = np.argsort(feature_importance)
    pos = np.arange(sorted_idx.shape[0]) + .5

    plt.subplot(1, 2, 2)
    plt.barh(pos, feature_importance[sorted_idx], align='center')
    plt.yticks(pos, np.array(selected_features)[sorted_idx])
    plt.xlabel('相对重要性')
    plt.title('GBDT 特征重要性')
    plt.tight_layout()
    plt.savefig('feature_importance1.png', dpi=150)


def plot_prediction_vs_actual(y_pred, y_test):
    plt.figure(figsize=(10, 6))
    plt.plot(y_pred, label='预测值')
    plt.plot(y_test.to_numpy(), label='实际值')
    plt.legend(['预测值', '实际值'])
    plt.title('GBDT预测薪资与实际薪资对比')
    plt.xlabel('样本')
    plt.ylabel('薪资')
    plt.savefig('prediction_vs_actual1.png', dpi=150)


def main():
    X, y, label_encoders, selected_features = load_and_preprocess_data('job_data.csv')
    model, X_train, X_test, y_train, y_test, best_iteration = train_model(X, y)

    # 调用绘图函数
    plot_training_error(model, X_train, X_test, y_train, y_test, best_iteration)
    plot_feature_importance(model, selected_features)

    y_pred = model.predict(X_test)
    plot_prediction_vs_actual(y_pred, y_test)

    joblib.dump(model, 'salary_GBDT.pkl')
    joblib.dump(label_encoders, 'GBDT_label_encoders.pkl')
    joblib.dump(selected_features, 'selected_features.pkl')
    print("模型及相关对象已保存")


if __name__ == "__main__":
    main()