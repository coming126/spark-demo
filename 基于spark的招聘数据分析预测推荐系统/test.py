from utils.getPublicData import getaverageCity, getsalarycategory, getjobData

print("===== 测试averageCity表 =====")
avg_city = getaverageCity()
print(f"数据行数：{avg_city.count()}")
avg_city.show(5)  # 直接打印Spark表前5条，看是否有数据

print("\n===== 测试salarycategory表 =====")
salary_cat = getsalarycategory()
print(f"数据行数：{salary_cat.count()}")
salary_cat.show(5)

print("\n===== 测试原始jobData表 =====")
job_data = getjobData()
print(f"数据行数：{job_data.count()}")
job_data.show(5)