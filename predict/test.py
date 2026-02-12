import pandas as pd
import numpy as np
import joblib
from sklearn.metrics import mean_squared_error, r2_score
import xgboost as xgb
import lightgbm as lgb
import matplotlib.pyplot as plt
import os

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


class ModelEnsembler:
    def __init__(self, model_info, data_path):
        """
        初始化模型集成器（无需指定target_column，因为avgSalary是动态生成的）
        """
        self.model_info = model_info
        self.data_path = data_path
        self.models = {}
        self.encoders = {}
        self.features = {}
        self.scalers = {}
        self.original_scores = {}
        self.ensemble_score = None

    def load_models(self):
        """加载所有模型及其配置"""
        for model_name, info in self.model_info.items():
            try:
                # 检查必需的文件路径
                required_files = ["model_path", "encoder_path", "feature_path"]
                for file_key in required_files:
                    if file_key not in info or not info[file_key]:
                        raise ValueError(f"{model_name} 缺少配置项: {file_key}")
                    if not os.path.exists(info[file_key]):
                        raise FileNotFoundError(f"{model_name} 的文件不存在: {info[file_key]}")

                # 加载模型
                if model_name == "xgb":
                    self.models[model_name] = xgb.Booster(model_file=info["model_path"])
                elif model_name == "lgb":
                    self.models[model_name] = lgb.Booster(model_file=info["model_path"])
                else:
                    self.models[model_name] = joblib.load(info["model_path"])

                # 加载编码器和特征
                self.encoders[model_name] = joblib.load(info["encoder_path"])
                self.features[model_name] = joblib.load(info["feature_path"])

                # 加载标准化器（如果有）
                if "scaler_path" in info and info["scaler_path"]:
                    if os.path.exists(info["scaler_path"]):
                        self.scalers[model_name] = joblib.load(info["scaler_path"])
                    else:
                        print(f"警告: {model_name} 标准化器不存在: {info['scaler_path']}")

                print(f"✅ 成功加载 {model_name} 模型")
            except Exception as e:
                print(f"❌ 加载 {model_name} 失败: {str(e)}")
                raise

    def preprocess_test_data(self, raw_data):
        """预处理测试数据：生成avgSalary并保留原始特征"""
        # 关键：动态生成avgSalary（与训练时逻辑一致）
        df = raw_data.copy()
        if 'minSalary' in df.columns and 'maxSalary' in df.columns:
            df['avgSalary'] = (df['minSalary'] + df['maxSalary']) / 2
        else:
            raise ValueError("测试数据缺少 'minSalary' 或 'maxSalary' 字段，无法生成 avgSalary")
        return df

    def preprocess_for_model(self, data, model_name):
        """针对特定模型的特征预处理"""
        # 筛选模型需要的特征
        features = self.features[model_name]
        X = data[features].copy()

        # 应用标签编码（与训练时逻辑一致）
        for col, encoder in self.encoders[model_name].items():
            if col in X.columns:
                X[col] = X[col].astype(str)
                # 处理未见过的类别
                mask = X[col].isin(encoder.classes_)
                if not mask.all():
                    X.loc[~mask, col] = "unknown"  # 用"unknown"代替未见过的类别
                X[col] = encoder.transform(X[col])

        # 应用标准化（如果有）
        if model_name in self.scalers:
            X = self.scalers[model_name].transform(X)

        return X

    def evaluate_individual_models(self, raw_test_data=None):
        """评估单个模型性能（使用动态生成的avgSalary作为标签）"""
        # 加载并预处理测试数据（生成avgSalary）
        if raw_test_data is None:
            raw_test_data = pd.read_csv(self.data_path)
        test_data = self.preprocess_test_data(raw_test_data)
        y_true = test_data['avgSalary'].values  # 使用生成的avgSalary作为真实标签

        print("\n===== 单个模型性能评估 =====")
        for model_name, model in self.models.items():
            # 预处理特征
            X_processed = self.preprocess_for_model(test_data, model_name)

            # 模型预测（兼容XGBoost的对数转换）
            if model_name == "xgb":
                dmatrix = xgb.DMatrix(X_processed)
                y_pred_log = model.predict(dmatrix)
                y_pred = np.exp(y_pred_log)  # 反转换（与训练时一致）
            elif model_name == "lgb":
                y_pred = model.predict(X_processed)
            else:
                y_pred = model.predict(X_processed)

            # 计算性能指标
            rmse = np.sqrt(mean_squared_error(y_true, y_pred))
            r2 = r2_score(y_true, y_pred)
            self.original_scores[model_name] = {"rmse": rmse, "r2": r2}

            print(f"{model_name}: RMSE={rmse:.4f}, R²={r2:.4f}")

        return self.original_scores

    def ensemble_predictions(self, raw_test_data=None, method="weighted", weights=None):
        """集成预测（使用动态生成的avgSalary作为标签）"""
        # 加载并预处理测试数据
        if raw_test_data is None:
            raw_test_data = pd.read_csv(self.data_path)
        test_data = self.preprocess_test_data(raw_test_data)
        y_true = test_data['avgSalary'].values

        # 获取各模型的预测结果
        predictions = {}
        for model_name, model in self.models.items():
            X_processed = self.preprocess_for_model(test_data, model_name)

            if model_name == "xgb":
                dmatrix = xgb.DMatrix(X_processed)
                y_pred = np.exp(model.predict(dmatrix))  # 反转换
            elif model_name == "lgb":
                y_pred = model.predict(X_processed)
            else:
                y_pred = model.predict(X_processed)

            predictions[model_name] = y_pred

        # 确定权重（默认基于R²）
        if weights is None:
            if method == "weighted":
                total_r2 = sum(self.original_scores[name]["r2"] for name in self.models)
                weights = {name: self.original_scores[name]["r2"] / total_r2 for name in self.models}
            else:
                weights = {name: 1 / len(self.models) for name in self.models}

        # 加权集成
        ensemble_pred = np.zeros_like(next(iter(predictions.values())))
        for name, pred in predictions.items():
            ensemble_pred += pred * weights[name]

        # 评估集成效果
        ensemble_rmse = np.sqrt(mean_squared_error(y_true, ensemble_pred))
        ensemble_r2 = r2_score(y_true, ensemble_pred)
        self.ensemble_score = {"rmse": ensemble_rmse, "r2": ensemble_r2, "weights": weights}

        print("\n===== 集成模型性能 =====")
        print(f"权重: {weights}")
        print(f"集成RMSE: {ensemble_rmse:.4f}, 集成R²: {ensemble_r2:.4f}")

        return ensemble_pred, self.ensemble_score

    def compare_models(self):
        """比较各模型性能并绘图"""
        if not self.original_scores or not self.ensemble_score:
            print("请先评估模型性能")
            return

        # 打印性能对比表
        print("\n===== 模型性能对比 =====")
        print(f"{'模型':<10} {'RMSE':<10} {'R²':<10}")
        print("-" * 30)
        for name, scores in self.original_scores.items():
            print(f"{name:<10} {scores['rmse']:.4f}   {scores['r2']:.4f}")
        print(f"{'集成':<10} {self.ensemble_score['rmse']:.4f}   {self.ensemble_score['r2']:.4f}")

        # 绘图
        self._plot_performance()

    def _plot_performance(self):
        """绘制性能对比图"""
        models = list(self.original_scores.keys()) + ["集成"]
        r2_scores = [self.original_scores[name]["r2"] for name in models[:-1]] + [self.ensemble_score["r2"]]
        rmse_scores = [self.original_scores[name]["rmse"] for name in models[:-1]] + [self.ensemble_score["rmse"]]

        plt.figure(figsize=(12, 5))
        # R²对比
        plt.subplot(1, 2, 1)
        plt.bar(models, r2_scores, color='skyblue')
        plt.title('模型R²分数对比')
        plt.ylim(0, max(r2_scores) * 1.2)
        # RMSE对比
        plt.subplot(1, 2, 2)
        plt.bar(models, rmse_scores, color='lightgreen')
        plt.title('模型RMSE对比')
        plt.tight_layout()
        plt.savefig('model_performance.png')
        print("性能对比图已保存为 model_performance.png")


def main():
    # 模型配置（确保路径正确）
    model_info = {
        "xgb": {
            "model_path": "salary_xgboost.json",
            "encoder_path": "xgboost_label_encoders.pkl",
            "feature_path": "xgboost_selected_features.pkl",
            "scaler_path": None  # 无标准化器
        },
        "lgb": {
            "model_path": "salary_lightgbm.txt",
            "encoder_path": "lightgbm_label_encoders.pkl",
            "feature_path": "lightgbm_selected_features.pkl",
            "scaler_path": None
        },
        "gbdt": {
            "model_path": "salary_GBDT.pkl",
            "encoder_path": "GBDT_label_encoders.pkl",
            "feature_path": "GBDT_selected_features.pkl",
            "scaler_path": None
        }
    }

    # 测试数据路径（应包含minSalary和maxSalary字段）
    test_data_path = "job_processed.csv"

    # 初始化并运行集成器
    ensembler = ModelEnsembler(model_info=model_info, data_path=test_data_path)
    ensembler.load_models()  # 加载模型
    ensembler.evaluate_individual_models()  # 评估单个模型
    ensembler.ensemble_predictions()  # 集成预测
    ensembler.compare_models()  # 比较性能

    # 保存结果
    joblib.dump({
        "original_scores": ensembler.original_scores,
        "ensemble_score": ensembler.ensemble_score
    }, "ensemble_results.pkl")
    print("\n结果已保存至 ensemble_results.pkl")


if __name__ == "__main__":
    main()