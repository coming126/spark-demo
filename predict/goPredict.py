import numpy as np
import pandas as pd
import joblib
import xgboost as xgb

def predict_salary_GBDT(**kwargs):
    model = joblib.load('salary_GBDT.pkl')
    label_encoders = joblib.load('GBDT_label_encoders.pkl')
    selected_features = joblib.load('selected_features.pkl')
    data = pd.DataFrame({feature: [kwargs[feature]] for feature in selected_features})

    for col in data.columns:
        if col in label_encoders:
            data[col] = label_encoders[col].transform(data[col])

    predicted_salary = model.predict(data)
    return predicted_salary[0]

def predict_salary_LGBM(**kwargs):
    model = joblib.load('salary_lightgbm.pkl')
    label_encoders = joblib.load('lightgbm_label_encoders.pkl')
    selected_features = joblib.load('features.pkl')
    data = pd.DataFrame({feature: [kwargs[feature]] for feature in selected_features})

    for col in data.columns:
        if col in label_encoders:
            data[col] = label_encoders[col].transform(data[col])

    predicted_salary = model.predict(data)
    return predicted_salary[0]

def predict_salary_xgboost(**kwargs):
    model = joblib.load('salary_xgboost.pkl')
    label_encoders = joblib.load('xgboost_label_encoders.pkl')
    selected_features = joblib.load('selected_features.pkl')
    data = pd.DataFrame({feature: [kwargs[feature]] for feature in selected_features})

    for col in data.columns:
        if col in label_encoders:
            data[col] = label_encoders[col].transform(data[col])

    data_dmatrix = xgb.DMatrix(data)

    predicted_log = model.predict(data_dmatrix)
    predicted_salary = np.expm1(predicted_log) 

    return predicted_salary[0]
"""
predicted_salary = predict_salary_GBDT(
    title="前端开发工程师",
    city="厦门",
    education="本科",
    workExperience="经验1-3年",
    companyPeople="2000人以上",
    totalTag="工具类产品/智能硬件 / 上市公司 ")

print(f'预测薪资: {predicted_salary:.2f}')
"""


