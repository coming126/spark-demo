import pandas as pd
import numpy as np
from scipy import stats
import re

df = pd.read_csv('job.csv')
print('数据基本信息：')
print(df.info())
print(df.shape)
print(df.head(5))
print("缺失值情况：")
print(df.isnull().sum())
print('数据重复值数量：', df.duplicated().sum())
print('最低薪资小于0的数量：', df[df['minSalary'] < 0].shape[0])
print('最高薪资小于0的数量：', df[df['maxSalary'] < 0].shape[0])

# 使用 Z-score 方法检测并处理 minSalary 和 maxSalary 的极端值
z_score_min = np.abs(stats.zscore(df['minSalary']))
z_score_max = np.abs(stats.zscore(df['maxSalary']))
# 保留 Z-score 绝对值小于 3 的数据（即非极端值）
df = df[(z_score_min < 3) & (z_score_max < 3)]

# 删除重复值
df = df.drop_duplicates()
category_patterns = [
    # 前端开发类
    (r'前端|web|vue|react|angular|flutter|js|javascript|html|css', '前端开发类'),
    # 嵌入式类
    (r'嵌入式|embedded|单片机|mcu|arm|TFT', '嵌入式类'),
    # 后端开发类
    (r'后端|java|net|asp|ruby|python|php|golang|go|node.js|c#|c|C|c语言|linux', '后端开发类'),
    # 测试类
    (r'测试|qa|qc|自动化测试|功能测试|性能测试|测试开发', '测试类'),
    # 算法类
    (r'算法|人工智能|ai|机器学习|深度学习|计算机视觉|nlp|大模型|机器人', '算法类'),
    # 运维类
    (r'运维|devops|云原生|容器|k8s|docker|系统维护', '运维类'),
    # 大数据类
    (r'大数据|数据开发|数据分析|hadoop|spark|flink|数仓|数据仓库|数据平台|爬虫', '大数据类'),
    # 安全类
    (r'安全|渗透|攻防|漏洞|信息安全|网络安全', '安全类'),
    # 全栈类
    (r'全栈|fullstack', '全栈类'),
    # 移动端开发类
    (r'安卓|android|ios|移动开发|kotlin|swift', '移动端开发类'),
    # 数据库开发/运维类
    (r'数据库|dba|数据建模|sql优化', '数据库开发/运维类'),
    # 区块链开发类
    (r'区块链|智能合约|链上开发|web3', '区块链开发类'),

]

def classify_job(title):
    title_lower = str(title).lower()
    for pattern, category in category_patterns:
        if re.search(pattern, title_lower):
            return category
    return '其他'

df['type'] = df['title'].apply(classify_job)

print("分类结果分布：")
print(df['type'].value_counts().sort_values(ascending=False))

df['totalTag'] = df.groupby('type')['totalTag'].transform(
    lambda x: x.fillna(x.mode()[0] if not x.mode().empty else np.nan))
remaining_null1 = df['totalTag'].isnull().sum()
print(f"填充后剩余空值数量：{remaining_null1}")

df['welfare'] = df['welfare'].str.replace('”', '', regex=False).str.replace('\n', '', regex=False).str.strip()

df['workTag'] = df.groupby('type')['workTag'].transform(
    lambda x: x.fillna(x.mode()[0] if not x.mode().empty else np.nan))
remaining_null2 = df['workTag'].isnull().sum()
print(f"填充后剩余空值数量：{remaining_null2}")

df['companyPeople'] = df['totalTag'].astype(str).str.split('/').str[-1].str.strip()

def process_total_tag(text):
    parts = text.split('/')
    if len(parts) > 1:
        new_text = '/'.join(parts[:-1])
    else:
        new_text = text
    new_text = new_text.replace(',', '/')
    return new_text

df['totalTag'] = df['totalTag'].apply(process_total_tag)


print("缺失值情况：")
print(df.isnull().sum())

df = df.drop_duplicates()

df.to_csv('job_data.csv')