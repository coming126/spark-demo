from pyspark.sql import SparkSession
import os
from pyspark.sql.functions import max , avg, desc, when, col, count, regexp_extract,round
from pyspark.sql.functions import col, when, sum

def ss() -> SparkSession:
    os.environ['HADOOP_HOME'] = r'F:\hadoop-3.1.0'
    os.environ['JAVA_HOME'] = r'F:\jdk\jdk1.8\jdk8'

    os.environ['PYSPARK_PYTHON'] = r'E:\anaconda\envs\pyspark310\python.exe'
    os.environ['PYSPARK_DRIVER_PYTHON'] = r'E:\anaconda\envs\pyspark310\python.exe'

    return SparkSession.builder \
        .master("local[*]") \
        .config("spark.driver.extraClassPath",
                r"F:\mysql_driver\mysql-connector-j-8.0.31.jar") \
        .config("spark.sql.warehouse.dir", "/user/hive/warehouse") \
        .enableHiveSupport() \
        .getOrCreate()

if __name__ == '__main__':
    spark = ss()
    try:
        jdbc_url = f"jdbc:mysql://spark01:3306/jobData"
        properties = {"user": 'root', "password": 'oamic'}
        jobData= spark.read.jdbc(jdbc_url, "jobData", properties=properties)

        #需求1：城市平均工资前10
        top_city=jobData.groupBy("city").agg(round(avg("maxSalary"), 0).alias("avg_max_salary")).orderBy(desc("avg_max_salary"))
        result1=top_city.limit(10)
        result1.createOrReplaceTempView("temp_averageCity")
        spark.sql("SELECT * FROM temp_averageCity").show()
        result1.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "averageCity"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        #需求2：工资区间
        jobData_classfiy=jobData.withColumn("salary_category",
                                           when(col("maxSalary").between(0,5000),"0-5k")
                                            .when(col("maxSalary").between(5000,7000),"5k-7k")
                                            .when(col("maxSalary").between(7000,10000),"7k-10k")
                                            .when(col("maxSalary").between(10000,20000),"10k-20k")
                                            .when(col("maxSalary")>20000,"20k以上")
                                            .otherwise("未分类"))
        result2=jobData_classfiy.groupBy("salary_category").agg(count("*").alias("count"))
        result2.createOrReplaceTempView("temp_salarycategory")
        spark.sql("SELECT * FROM temp_salarycategory").show()
        result2.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "salarycategory"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        #需求3：工作经验分析
        result3=jobData.groupBy("workExperience").agg(
                                                    round(avg("maxSalary"), 0).alias("avg_max_salary"),
                                                    round(avg("minSalary"), 0).alias("avg_min_salary"))\
                                                    .orderBy("workExperience")
        result3.createOrReplaceTempView("temp_expSalary")
        spark.sql("SELECT * FROM temp_expSalary").show()
        result3.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "expSalary"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        #需求4：城市分布
        result4=jobData.groupBy("city").count()
        result4.createOrReplaceTempView("temp_addresssum")
        spark.sql("SELECT * FROM temp_addresssum").show()
        result4.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "addresssum"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        #需求5：人口区间
        people_classfiy = jobData.withColumn(
            "people_category",
            when(col("companyPeople").rlike(r'^少于15人$'), "0-15")
            .when(col("companyPeople").rlike(r'^15-50人$'), "15-50")
            .when(col("companyPeople").rlike(r'^50-150人$'), "50-150")
            .when(col("companyPeople").rlike(r'^150-500人$'), "150-500")
            .when(col("companyPeople").rlike(r'^500-2000人$'), "500-2000")
            .when(col("companyPeople").rlike(r'^2000人以上$'), "2000以上")
            .otherwise("未分类")
        )
        result5 = people_classfiy.groupBy("people_category").agg(
            count("*").alias("count")
        ).orderBy(
            regexp_extract(col("people_category"), r'(\d+)', 1).cast("int")
        )
        result5.createOrReplaceTempView("temp_peoplecategory")
        spark.sql("SELECT * FROM temp_peoplecategory").show()
        result5.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "peoplecategory"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        #top10
        top_10_salary=jobData.orderBy(col("maxSalary").desc()).limit(10)
        top_10_salary.createOrReplaceTempView("temp_salaryTop")
        spark.sql("SELECT * FROM temp_salaryTop").show()
        top_10_salary.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "salaryTop"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        #需求6：行业薪资分析
        result6 = jobData.groupBy("type").agg(
            sum(when(col("maxSalary") <= 5000, 1).otherwise(0)).alias("0-5000"),
            sum(when((col("maxSalary") > 5000) & (col("maxSalary") <= 7000), 1).otherwise(0)).alias("5001-7000"),
            sum(when((col("maxSalary") > 7000) & (col("maxSalary") <= 10000), 1).otherwise(0)).alias("7001-10000"),
            sum(when((col("maxSalary") > 10000) & (col("maxSalary") <= 20000), 1).otherwise(0)).alias("10001-20000"),
            sum(when(col("maxSalary") > 20000, 1).otherwise(0)).alias("20000以上")
        )
        result6.createOrReplaceTempView("temp_typeSalary")
        spark.sql("SELECT * FROM temp_typeSalary").show()
        result6.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "typeSalary"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        #需求7：行业平均薪资
        result7 = jobData.groupBy("type").agg(round(avg(col("maxSalary")), 0).alias("avg_max_salary"))
        result7.createOrReplaceTempView("temp_averageType")
        spark.sql("SELECT * FROM temp_averageType").show()
        result7.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "averageType"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        #需求8 经验平均薪资和个数
        result8=jobData.groupBy("workExperience").agg(
            round(avg(col("maxSalary")),0).alias("avg_max_salary"),
            count("*").alias("count")
        )
        result8.createOrReplaceTempView("temp_averageExperience")
        spark.sql("SELECT * FROM temp_averageExperience").show()
        result8.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "averageExperience"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        #需求9：学历
        result9=jobData.groupBy("education").agg(
            count("*").alias("count")
        )
        result9.createOrReplaceTempView("temp_educationCount")
        spark.sql("SELECT * FROM temp_educationCount").show()
        result9.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "educationCount"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        # 需求10：行业个数
        result10 = jobData.groupBy("type").agg(
            count("*").alias("count")
        )
        result10.createOrReplaceTempView("temp_typeCount")
        spark.sql("SELECT * FROM temp_typeCount").show()
        result10.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "typeCount"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        # 需求11：各类型最大值
        result11 = jobData.groupBy("type").agg(
            max("maxSalary").alias("max_salary")
        )
        result11.createOrReplaceTempView("temp_typeMax")
        spark.sql("SELECT * FROM temp_typeMax").show()
        result11.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "typeMax"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        #需求12：各城市薪资情况
        conditions=[
            (col("maxSalary")<=5000,"0-5000"),
            ((col("maxSalary")>5000)&(col("maxSalary")<=7000),"5001-7000"),
            ((col("maxSalary")>7000)&(col("maxSalary")<=10000),"7001-10000"),
            ((col("maxSalary")>10000)&(col("maxSalary")<=20000),"10001-20000"),
            (col("maxSalary")>20000,"20000以上")
        ]
        result12=jobData.groupBy("city").agg(
            *[count(when(condition,1)).alias(range_name) for condition,range_name in conditions])
        result12.createOrReplaceTempView("temp_citySalary")
        spark.sql("SELECT * FROM temp_citySalary").show()
        result12.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "citySalary"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()

        # 需求13：城市人数
        conditionsTwo = [
            (col("companyPeople").rlike(r'^少于15人$'), "0-15"),
            (col("companyPeople").rlike(r'^15-50人$'), "15-50"),
            (col("companyPeople").rlike(r'^50-150人$'), "50-150"),
            (col("companyPeople").rlike(r'^150-500人$'), "150-500"),
            (col("companyPeople").rlike(r'^500-2000人$'), "500-2000"),
            (col("companyPeople").rlike(r'^2000人以上$'), "2000以上"),
        ]
        result13 = jobData.groupBy("city").agg(
            *[count(when(condition, 1)).alias(range_name) for condition, range_name in conditionsTwo]
        )
        result13.createOrReplaceTempView("temp_cityPeople")
        spark.sql("SELECT * FROM temp_cityPeople").show()
        result13.write.mode("overwrite"). \
            format("jdbc"). \
            option("url", "jdbc:mysql://spark01:3306/jobData"). \
            option("dbtable", "cityPeople"). \
            option("user", "root"). \
            option("password", "oamic"). \
            option("encoding", "utf-8"). \
            save()
    finally:
        spark.stop()