import pandas as pd
from matplotlib import pyplot as plt

df = pd.read_csv('job_data.csv')
# 查看 object 类型字段的分布情况
object_columns = df.select_dtypes(include=['object']).columns
for column in object_columns:
    print(f'{column}的分布情况：')
    print(df[column].value_counts())

# 查看数值类型字段的分布情况
numeric_columns = df.select_dtypes(include=['int64']).columns
for column in numeric_columns:
    print(f'{column}的分布情况：')
    print(df[column].describe())

# 查看字段间的相关性，保留两位小数
print("字段间的相关性：")
print(df[['minSalary', 'maxSalary']].corr().round(2))

df['avgSalary'] = (df['minSalary'] + df['maxSalary']) / 2

plt.hist(df['avgSalary'])
plt.savefig('avgSalary.png')

print('计算目标变量值的偏度与峰度')
print("Skewness: %f" % df['avgSalary'].skew())
print('\n')
print("Kurtosis: %f" % df['avgSalary'].kurt())
print('\n')
