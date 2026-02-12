from pyspark import SparkContext
from pyspark.sql import SparkSession
import os
from pyspark.sql.functions import monotonically_increasing_id
from pyspark.sql.types import StringType, StructType, IntegerType

def ss() -> SparkSession:
    os.environ['HADOOP_HOME'] = r'F:\hadoop-3.1.0'
    os.environ['JAVA_HOME'] = r'F:\jdk\jdk1.8\jdk8'

    os.environ['PYSPARK_PYTHON'] = r'E:\anaconda\envs\pyspark310\python.exe'
    os.environ['PYSPARK_DRIVER_PYTHON'] = r'E:\anaconda\envs\pyspark310\python.exe'
    return SparkSession.builder \
        .master("local[*]") \
        .config("spark.driver.extraClassPath",
                r"F:\mysql_driver\mysql-connector-j-8.0.31.jar")\
        .getOrCreate()

if __name__ == '__main__':
    spark = ss()
    try:
        sc: SparkContext = spark.sparkContext
        #'type','title','companyTitle','minSalary','maxSalary','workExperience','education','totalTag','companyPeople','workTag','welfare','imgSrc','city'
        schema=StructType().add("type", StringType(),nullable= True).\
            add("title", StringType(),nullable= True).\
            add("companyTitle", StringType(),nullable= True).\
            add("minSalary", IntegerType(),nullable= True).\
            add("maxSalary", IntegerType(),nullable= True).\
            add("workExperience", StringType(),nullable= True).\
            add("education", StringType(),nullable= True).\
            add("totalTag", StringType(),nullable= True).\
            add("companyPeople", StringType(),nullable= True).\
            add("workTag", StringType(),nullable= True).\
            add("welfare", StringType(),nullable= True).\
            add("imgSrc", StringType(),nullable= True).\
            add("city", StringType(),nullable= True)

        df=spark.read.format("csv").\
            option("sep", ",").\
            option("quote", '"'). \
            option("escape", '"'). \
            option("header", "true"). \
            option("encoding", "utf-8"). \
            schema(schema=schema).\
            load("../process/job_data.csv")

        df=df.withColumn("id", monotonically_increasing_id())

        df.show()

        #sql
        df.write.mode("overwrite").\
            format("jdbc").\
            option("url","jdbc:mysql://spark01:3306/jobData").\
            option("dbtable","jobData").\
            option("user","root").\
            option("password","oamic").\
            option("encoding","utf-8").\
            save()
    finally:
        # 停止 SparkContext
        spark.stop()