# 基于Spark的招聘数据分析预测推荐系统

## 📋 项目简介

本项目是一个基于Apache Spark的大规模招聘数据分析与预测推荐系统，采用Django作为Web框架，集成了数据爬取、清洗、分析、可视化、薪资预测和职位推荐等功能模块。

### 🔧 核心功能
- **数据爬取**：自动从拉勾网爬取招聘信息
- **数据处理**：使用Spark进行大规模数据清洗和预处理
- **数据分析**：多维度统计分析（薪资、城市、行业等）
- **数据可视化**：丰富的图表展示各类统计结果
- **薪资预测**：基于机器学习的薪资预测模型
- **智能推荐**：混合推荐算法为用户推荐合适职位
- **词云分析**：职位福利和发展方向的词云可视化

## 🛠️ 技术架构

### 后端技术栈
- **Web框架**：Django 5.2.4
- **大数据处理**：Apache Spark 3.x
- **数据库**：
  - MySQL（主数据存储）
  - SQLite（Django默认数据库）
- **机器学习**：
  - Scikit-learn（推荐算法）
  - XGBoost（薪资预测）
  - LightGBM（薪资预测）
  - scikit-learn GBDT（薪资预测）

### 前端技术栈
- **模板引擎**：Django Templates
- **数据可视化**：ECharts.js
- **样式框架**：自定义CSS
- **地图可视化**：echarts/map/js/china.js

### 爬虫技术
- **自动化工具**：Selenium WebDriver
- **浏览器驱动**：Microsoft Edge Driver
- **数据存储**：CSV格式临时存储

## 📦 环境依赖

### Python版本要求
- Python 3.8+

### 核心依赖包

#### Django相关
```bash
Django==5.2.4
django-cors-headers==4.3.1
mysqlclient==2.2.0
```

#### 数据处理与分析
```bash
pandas==1.5.3
numpy==1.24.3
scipy==1.10.1
```

#### 大数据处理
```bash
pyspark==3.4.0
py4j==0.10.9.7
```

#### 机器学习
```bash
scikit-learn==1.3.0
xgboost==1.7.6
lightgbm==3.3.5
```

#### 爬虫相关
```bash
selenium==4.11.2
```

#### 文本处理与可视化
```bash
jieba==0.42.1
wordcloud==1.9.2
matplotlib==3.7.2
Pillow==10.0.0
```

#### 其他工具
```bash
typing_extensions==4.7.1
```

### 系统环境依赖

#### Java环境
- **JDK版本**：Java 8 (JDK 1.8)
- **安装路径示例**：`F:\jdk\jdk1.8\jdk8`

#### Hadoop环境
- **Hadoop版本**：Hadoop 3.1.0
- **安装路径示例**：`F:\hadoop-3.1.0`

#### 数据库驱动
- **MySQL Connector/J**：8.0.31
- **驱动路径示例**：`F:\mysql_driver\mysql-connector-j-8.0.31.jar`

#### Python环境
- **推荐使用Anaconda**：创建独立环境
- **环境名称示例**：`pyspark310`
- **Python路径示例**：`E:\anaconda\envs\pyspark310\python.exe`

## ⚙️ 环境配置

### 1. Python虚拟环境搭建

```bash
# 创建虚拟环境
conda create -n recruitment_analysis python=3.8

# 激活环境
conda activate recruitment_analysis

# 安装基础依赖
pip install -r requirements.txt
```

### 2. Java环境配置

```bash
# 设置JAVA_HOME环境变量
set JAVA_HOME=F:\jdk\jdk1.8\jdk8
set PATH=%JAVA_HOME%\bin;%PATH%

# 验证安装
java -version
javac -version
```

### 3. Hadoop环境配置

```bash
# 设置HADOOP_HOME环境变量
set HADOOP_HOME=F:\hadoop-3.1.0
set PATH=%HADOOP_HOME%\bin;%PATH%

# 验证安装
hadoop version
```

### 4. Spark配置

在代码中已配置Spark环境变量：
```python
os.environ['PYSPARK_PYTHON'] = r'E:\anaconda\envs\pyspark310\python.exe'
os.environ['PYSPARK_DRIVER_PYTHON'] = r'E:\anaconda\envs\pyspark310\python.exe'
```

### 5. 数据库配置

修改 `settings.py` 中的数据库配置：
```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": "your_database_name",
        "USER": "your_username",
        "PASSWORD": "your_password",
        "HOST": "your_host",
        "PORT": "3306"
    }
}
```

### 6. MySQL连接配置

在Spark相关文件中配置MySQL连接：
```python
jdbc_url = "jdbc:mysql://your_mysql_host:3306/your_database"
properties = {
    "user": "your_username", 
    "password": "your_password"
}
```

## 🚀 快速启动

### 1. 初始化项目

```bash
# 克隆项目
git clone <repository_url>
cd 基于spark的招聘数据分析预测推荐系统

# 安装依赖
pip install -r requirements.txt

# 数据库迁移
python manage.py makemigrations
python manage.py migrate

# 创建超级用户（可选）
python manage.py createsuperuser
```

### 2. 启动服务

```bash
# 启动Django开发服务器
python manage.py runserver

# 访问地址
http://127.0.0.1:8000/
```

### 3. 数据准备流程

#### 步骤1：数据爬取
```bash
cd spiders
python spider.py
```

#### 步骤2：数据清洗
```bash
cd process
python data_process.py
```

#### 步骤3：Spark数据分析
```bash
cd spark
python sparkAna.py
```

#### 步骤4：词云生成
```bash
cd Cloud
python wordCloud.py
```

## 📊 功能模块说明

### 1. 用户认证模块
- 用户注册/登录
- 密码找回
- Token认证机制
- 会话管理

### 2. 数据可视化模块
- **首页仪表板**：综合数据概览
- **薪资分析**：各维度薪资统计
- **教育背景**：学历与经验分析
- **行业分布**：热门行业统计
- **城市分析**：地区就业情况

### 3. 职位管理模块
- 职位浏览与搜索
- 收藏功能
- 收藏历史查看

### 4. 预测推荐模块
- **薪资预测**：基于职位特征预测薪资
- **智能推荐**：个性化职位推荐
- **热门统计**：推荐职位热度分析

### 5. 词云分析模块
- 职位类型词云
- 工作标签词云
- 福利待遇词云

## 🗂️ 项目结构

```
基于spark的招聘数据分析预测推荐系统/
├── myApp/                 # 主应用模块
│   ├── api/              # API接口
│   ├── templates/        # HTML模板
│   ├── models.py         # 数据模型
│   ├── views.py          # 视图函数
│   └── urls.py           # URL路由
├── predict/              # 预测模型
│   ├── predict.py        # 预测主程序
│   ├── goPredict.py      # 预测接口
│   └── *.pkl             # 模型文件
├── spark/                # Spark分析
│   ├── sparkAna.py       # 数据分析
│   └── sparkFir.py       # Spark初始化
├── spiders/              # 爬虫模块
│   └── spider.py         # 拉勾网爬虫
├── process/              # 数据处理
│   └── data_process.py   # 数据清洗
├── utils/                # 工具函数
│   ├── getChartData.py   # 图表数据获取
│   └── getPublicData.py  # 公共数据接口
├── Cloud/                # 词云生成
│   └── wordCloud.py      # 词云处理
├── static/               # 静态资源
│   ├── css/             # 样式文件
│   ├── js/              # JavaScript文件
│   └── img/             # 图片资源
├── templates/            # 模板文件
├── requirements.txt      # 依赖包列表
└── manage.py            # Django管理脚本
```

## 🔧 开发注意事项

### 1. 环境变量配置
所有涉及路径的配置都需要根据实际环境进行修改：
- Java安装路径
- Hadoop安装路径
- Python解释器路径
- MySQL驱动路径

### 2. 数据库连接
- 确保MySQL服务正常运行
- 创建相应的数据库和表结构
- 配置正确的连接参数

### 3. Spark配置
- 确保Java和Hadoop环境正确配置
- 根据硬件资源调整Spark配置参数
- 注意内存分配和并行度设置

### 4. 爬虫使用
- 遵守网站robots.txt协议
- 控制爬取频率避免被封IP
- 定期更新Cookie和User-Agent

## 📈 性能优化建议

### 1. 数据库优化
- 添加适当的索引
- 定期清理历史数据
- 使用连接池优化连接

### 2. Spark优化
- 调整executor内存和核心数
- 合理设置分区数
- 使用缓存避免重复计算

### 3. Web应用优化
- 启用静态文件压缩
- 使用CDN加速资源加载
- 实现数据缓存机制

## 🐛 常见问题解决

### 1. Spark启动失败
```
问题：Py4JJavaError: An error occurred while calling None.org.apache.spark.api.java.JavaSparkContext
解决：检查JAVA_HOME和HADOOP_HOME环境变量配置
```

### 2. MySQL连接错误
```
问题：django.db.utils.OperationalError: (2003, "Can't connect to MySQL server")
解决：确认MySQL服务运行状态和连接参数正确性
```

### 3. 爬虫被封
```
问题：selenium.common.exceptions.WebDriverException
解决：更换User-Agent，添加随机延时，使用代理IP
```

### 4. 中文显示乱码
```
问题：词云或图表中文显示异常
解决：确保字体文件存在，设置正确的字符编码
```

## 📄 许可证

本项目仅供学习交流使用，请遵守相关法律法规和网站使用条款。

## 👥 贡献者

感谢所有参与项目的开发人员！

## 📞 联系方式

如有问题或建议，请通过以下方式联系：
- 提交Issue
- 发送邮件至项目维护者

---
*最后更新时间：2024年*