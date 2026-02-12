from pyspark.sql import SparkSession
import os

def ss() -> SparkSession:
    os.environ['HADOOP_HOME'] = r'F:\hadoop-3.1.0'
    os.environ['JAVA_HOME'] = r'F:\jdk\jdk1.8\jdk8'

    os.environ['PYSPARK_PYTHON'] = r'E:\anaconda\envs\pyspark310\python.exe'
    os.environ['PYSPARK_DRIVER_PYTHON'] = r'E:\anaconda\envs\pyspark310\python.exe'

    # 创建 SparkSession
    return SparkSession.builder \
        .master("local[*]") \
        .config("spark.driver.extraClassPath",
                r"F:\mysql_driver\mysql-connector-j-8.0.31.jar") \
        .getOrCreate()

spark=ss()
jdbc_url = f"jdbc:mysql://spark01:3306/jobData"
properties = {"user": 'root', "password": 'oamic'}
def getjobData():
    jobData = spark.read.jdbc(jdbc_url, "jobData", properties=properties)
    return jobData
def getaverageCity():
    averageCity=spark.read.jdbc(jdbc_url, "averageCity", properties=properties)
    return averageCity
def getsalarycategory():
    salarycategory=spark.read.jdbc(jdbc_url, "salarycategory", properties=properties)
    return salarycategory

def getexpSalary():
    expSalary=spark.read.jdbc(jdbc_url, "expSalary", properties=properties)
    return expSalary

def getaddresssum():
    addresssum=spark.read.jdbc(jdbc_url, "addresssum", properties=properties)
    return addresssum

def getpeoplecategory():
    peoplecategory=spark.read.jdbc(jdbc_url, "peoplecategory", properties=properties)
    return peoplecategory
def getsalaryTop():
    salaryTop=spark.read.jdbc(jdbc_url, "salaryTop", properties=properties)
    return salaryTop
def gettypeSalary():
    typeSalary=spark.read.jdbc(jdbc_url, "typeSalary", properties=properties)
    return typeSalary
def getaverageType():
    averageType=spark.read.jdbc(jdbc_url, "averageType", properties=properties)
    return averageType
def getaverageExperience():
    averageExperience=spark.read.jdbc(jdbc_url, "averageExperience", properties=properties)
    return averageExperience

def geteducationCount():
    educationCount=spark.read.jdbc(jdbc_url, "educationCount", properties=properties)
    return educationCount
def gettypeCount():
    typeCount=spark.read.jdbc(jdbc_url, "typeCount", properties=properties)
    return typeCount

def gettypeMax():
    typeMax=spark.read.jdbc(jdbc_url, " typeMax", properties=properties)
    return typeMax
def getcitySalary():
    citySalary=spark.read.jdbc(jdbc_url, "citySalary", properties=properties)
    return citySalary

def getcityPeople():
    cityPeople=spark.read.jdbc(jdbc_url, "cityPeople", properties=properties)
    return cityPeople


