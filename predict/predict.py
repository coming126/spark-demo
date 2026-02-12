import pandas as pd
import matplotlib
matplotlib.use('TkAgg')
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import mean_squared_error, r2_score
import xgboost as xgb

def clean_title(title):
    for char in ['（', '(', '[']:
        index = title.find(char)
        if index != -1:
            return title[:index].strip()
    return title.strip()


def load_and_preprocess_data(file_path):
    df = pd.read_csv(file_path)
    df['title'] = df['title'].apply(clean_title)
    df['avgSalary'] = (df['minSalary'] + df['maxSalary']) / 2
    selected_features = ['workExperience', 'education', 'companyPeople', 'city', 'title', 'workTag']
    X = df[selected_features].copy()
    y = df['avgSalary']

    label_encoders = {}
    for col in X.columns:
        if X[col].dtype == 'object':
            le = LabelEncoder()
            X[col] = le.fit_transform(X[col])
            label_encoders[col] = le

    return X, y, label_encoders, selected_features


def train_and_evaluate_models(X, y):
    """训练并评估多个回归模型"""
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)

    models = {
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=100, max_depth=5),
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=100, max_depth=5),
        "XGBoost": xgb.XGBRegressor(n_estimators=100, max_depth=5, learning_rate=0.1)
    }

    results = {}
    for name, model in models.items():
        print(f"\n训练 {name} 模型...")
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)
        results[name] = {
            "model": model,
            "rmse": rmse,
            "r2": r2,
            "y_pred": y_pred
        }

        print(f"{name} 模型评估结果：")
        print(f"R² 分数：{r2:.4f}")
        print(f"均方根误差：{rmse:.2f}")

    best_model_name = min(results, key=lambda k: results[k]["rmse"])
    best_model = results[best_model_name]["model"]
    print(f"\n最佳模型：{best_model_name} (RMSE: {results[best_model_name]['rmse']:.2f})")

    return results, best_model, X_train, X_test, y_train, y_test

def plot_training_error(model, X_test, y_test, n_estimators=500):
    test_score = np.zeros((n_estimators,), dtype=np.float64)
    for i, y_pred in enumerate(model.staged_predict(X_test)):
        test_score[i] = mean_squared_error(y_test, y_pred)

    plt.figure(figsize=(12, 6))
    plt.subplot(1, 2, 1)
    plt.title('Deviance')
    plt.plot(np.arange(n_estimators) + 1, model.train_score_, 'b-',
             label='Training Set Deviance')
    plt.plot(np.arange(n_estimators) + 1, test_score, 'r-',
             label='Test Set Deviance')
    plt.legend(loc='upper right')
    plt.xlabel('Iterations')
    plt.ylabel('Deviance')


def plot_feature_importance(model, selected_features):
    if hasattr(model, 'feature_importances_'):
        feature_importance = model.feature_importances_
        feature_importance = 100.0 * (feature_importance / feature_importance.max())
        sorted_idx = np.argsort(feature_importance)
        pos = np.arange(sorted_idx.shape[0]) + .5

        plt.figure(figsize=(10, 6))
        plt.rcParams['font.sans-serif'] = ['SimHei']
        plt.rcParams['axes.unicode_minus'] = False
        plt.barh(pos, feature_importance[sorted_idx], align='center')
        plt.yticks(pos, np.array(selected_features)[sorted_idx])
        plt.xlabel('Relative Importance')
        plt.title('Variable Importance')
        plt.tight_layout()
        plt.savefig('feature_importance.png', dpi=150)
    else:
        print(f"{model.__class__.__name__} 不支持特征重要性计算")

def plot_prediction_vs_actual(y_pred, y_test, model_name="模型"):
    plt.figure(figsize=(10, 6))
    plt.plot(y_pred[:50], label='预测值')
    plt.plot(y_test.to_numpy()[:50], label='实际值')
    plt.legend()
    plt.title(f'{model_name} - 预测薪资与实际薪资对比')
    plt.xlabel('样本')
    plt.ylabel('薪资')
    plt.savefig(f'prediction_vs_actual_{model_name}.png', dpi=150)


def compare_model_performance(results):
    """比较不同模型的性能"""
    model_names = list(results.keys())
    r2_scores = [results[name]["r2"] for name in model_names]
    rmse_scores = [results[name]["rmse"] for name in model_names]

    plt.figure(figsize=(14, 6))

    # R² 分数比较
    plt.subplot(1, 2, 1)
    plt.bar(model_names, r2_scores, color='skyblue')
    plt.ylim(0, 1)
    plt.title('模型 R^2分数比较')
    plt.xlabel('模型')
    plt.ylabel(' R^2分数')
    plt.xticks(rotation=45)

    # RMSE 比较
    plt.subplot(1, 2, 2)
    plt.bar(model_names, rmse_scores, color='salmon')
    plt.title('模型 RMSE 比较')
    plt.xlabel('模型')
    plt.ylabel('均方根误差')
    plt.xticks(rotation=45)

    plt.tight_layout()
    plt.savefig('model_comparison.png', dpi=150)

def main():
    X, y, label_encoders, selected_features = load_and_preprocess_data('job_processed1.csv')
    results, best_model, X_train, X_test, y_train, y_test = train_and_evaluate_models(X, y)

    if hasattr(best_model, 'staged_predict'):
        params = {'n_estimators': 500, 'max_depth': 6, 'min_samples_split': 2, 'loss': 'squared_error'}
        if isinstance(best_model, GradientBoostingRegressor):
            clf = GradientBoostingRegressor(**params)
            clf.fit(X_train, y_train)
            plot_training_error(clf, X_test, y_test)

    plot_feature_importance(best_model, selected_features)

    for name, result in results.items():
        plot_prediction_vs_actual(result["y_pred"], y_test, name)

    compare_model_performance(results)


if __name__ == "__main__":
    main()