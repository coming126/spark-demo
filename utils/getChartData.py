import os
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "基于spark的招聘数据分析预测推荐系统.settings")
django.setup()
from utils.getPublicData import *
from myApp.models import *
import pandas as pd
from collections import defaultdict
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def getIndexData():
    averageCity= getaverageCity()
    rows = averageCity.select("city", "avg_max_salary").collect()
    averageCityX = [row.city for row in rows]
    averageCityY = [row.avg_max_salary for row in rows]
    print(f"城市列表: {averageCityX}\n薪资列表: {averageCityY}")

    salarycategoryList=getsalarycategory()
    rows = salarycategoryList.select("salary_category", "count").collect()
    salarycategoryData = [{"name": row.salary_category, "value": row["count"]} for row in rows]
    print("薪资类别列表:", salarycategoryData)

    expSalaryList=getexpSalary()
    rows = expSalaryList.select("workExperience", "avg_max_salary","avg_min_salary").collect()
    expSalaryX=[row.workExperience for row in rows]
    expSalaryY1=[row.avg_max_salary for row in rows]
    expSalaryY2=[row.avg_min_salary for row in rows]
    print(f"经验列表: {expSalaryX}\n最大薪资列表: {expSalaryY1}\n最小薪资列表: {expSalaryY2}")

    peoplecategoryList=getpeoplecategory()
    rows = peoplecategoryList.select("people_category", "count").collect()
    peoplecategoryData = [{"name": row.people_category, "value": row["count"]}for row in rows]
    print(f"人群类别列表: {peoplecategoryData}")

    addresssumList=getaddresssum()
    rows = addresssumList.select("city", "count").collect()
    addresssumData = [{"name": row.city, "value": row["count"]} for row in rows]
    print(f"城市列表: {addresssumData}")

    salaryTopList=getsalaryTop()
    rows = salaryTopList.select("Type", "title", "companyTitle", "minSalary", "maxSalary", "workExperience",
                                       "education", "totalTag", "companyPeople", "workTag", "welfare", "imgSrc", "city",
                                       "id").collect()
    salaryTopData = [{"Type": row.Type, "title": row.title, "companyTitle": row.companyTitle, "minSalary": row.minSalary,
                      "maxSalary": row.maxSalary, "workExperience": row.workExperience, "education": row.education,
                      "totalTag": row.totalTag, "companyPeople": row.companyPeople, "workTag": row.workTag,
                      "welfare": row.welfare, "imgSrc": row.imgSrc, "city": row.city ,"id":row.id} for row in rows]
    print(f"薪资top10列表: {salaryTopData}")
    return averageCityX, averageCityY, salarycategoryData, expSalaryX, expSalaryY1, expSalaryY2, peoplecategoryData,\
        addresssumData,salaryTopData

def addHistoryData(userInfo,jobId):
    hisData=History.objects.filter(user=userInfo,jobId=jobId)
    if len(hisData):
        hisData[0].count+=1
        hisData[0].save()
    else:
        History.objects.create(user=userInfo,jobId=jobId)

def getUserHistory(userInfo):
    dataList=list(History.objects.filter(user=userInfo).order_by('-count'))
    jobIdList=[]
    for i in dataList:
        jobIdList.append(i.jobId)
    print(jobIdList)
    jobList=[]
    jobData=getjobData()
    jobData.createOrReplaceTempView("jobData")
    for i in jobIdList:
        query = f"SELECT * FROM jobData WHERE id = {int(i)}"
        x = list(spark.sql(query).collect()[0])
        print(x)
        jobList.append(x)
    return jobList

def changePwd(username, newpassword, ckpassword):
    if not all([username, newpassword, ckpassword]):
        return '请填写完整信息'

    if len(newpassword) < 6:
        return '新密码长度至少为6位'

    if newpassword != ckpassword:
        return '两次输入的新密码不一致'

    try:
        user = User.objects.get(username=username)
        user.password = newpassword
        user.save()
        return 'success'
    except User.DoesNotExist:
        return '用户名不存在'

def hybrid_recommend(userInfo, content_weight=0.6, cf_weight=0.4, top_n=30):
    user_history = getUserHistory(userInfo)
    job_id_list = [job[13] for job in user_history] if user_history else []
    if not job_id_list:
        raise ValueError("jobIdList为空")
    recent_job_id = job_id_list[0]

    jobData = getjobData()
    jobData.createOrReplaceTempView("jobData")
    if jobData.rdd.isEmpty():
        raise ValueError("职位数据为空")

    job_pd = jobData.toPandas()

    # 基于内容推荐
    def content_recs():
        tfidf = TfidfVectorizer()
        tfidf_matrix = tfidf.fit_transform(job_pd['title'])
        cosine_sim = cosine_similarity(tfidf_matrix)

        realJob = spark.sql(f"SELECT title FROM jobData WHERE id = {recent_job_id}").collect()[0]['title']
        target_idx = job_pd[job_pd['title'] == realJob].index[0]

        sim_scores = sorted(
            [(i, cosine_sim[target_idx][i]) for i in range(len(cosine_sim[target_idx])) if i != target_idx],
            key=lambda x: x[1], reverse=True
        )[:20]
        return [(job_pd.iloc[i]['id'], score) for i, score in sim_scores]

    # 基于用户的协同过滤推荐
    def cf_recs():
        all_history = History.objects.values('user_id', 'jobId', 'count')
        if not all_history:
            return []

        interactions_df = pd.DataFrame(list(all_history))
        user_job_matrix = pd.pivot_table(
            interactions_df, index='user_id', columns='jobId', values='count', fill_value=0
        )

        current_user_id = userInfo.id
        if current_user_id not in user_job_matrix.index:
            return []

        user_sim = cosine_similarity(user_job_matrix)
        user_idx = user_job_matrix.index.get_loc(current_user_id)
        similar_users = sorted(
            [(i, user_sim[user_idx][i]) for i in range(len(user_sim[user_idx])) if i != user_idx],
            key=lambda x: x[1], reverse=True
        )[:10]

        job_scores = defaultdict(float)
        for sim_idx, sim_score in similar_users:
            sim_user_id = user_job_matrix.index[sim_idx]
            for _, job in interactions_df[interactions_df['user_id'] == sim_user_id].iterrows():
                job_scores[job['jobId']] += sim_score * job['count']

        return [(job_id, score) for job_id, score in job_scores.items() if job_id not in job_id_list]

    hybrid_scores = defaultdict(float)
    content = content_recs()
    if content:
        max_content = max([s for _, s in content])
        if max_content > 1e-6:
            for job_id, score in content:
                hybrid_scores[job_id] += (score / max_content) * content_weight

    cf = cf_recs()
    if cf:
        max_cf = max([s for _, s in cf])
        if max_cf > 1e-6:
            for job_id, score in cf:
                hybrid_scores[job_id] += (score / max_cf) * cf_weight

    sorted_job_ids = [j for j, _ in sorted(hybrid_scores.items(), key=lambda x: x[1], reverse=True)[:top_n]]

    if not sorted_job_ids:
        hot_jobs = spark.sql("SELECT * FROM jobData ORDER BY maxSalary DESC LIMIT 10").collect()
        return [list(job) for job in hot_jobs]

    recommendList = []
    for job_id in sorted_job_ids:
        result = spark.sql(f"SELECT * FROM jobData WHERE id = {int(job_id)}").collect()
        if result:
            recommendList.append(list(result[0]))

    return recommendList

def calculate_interest_score(avg_duration, view_count, last_duration):
    """
    计算兴趣评分（0-100分）
    规则：
    - 平均停留时长得分：30秒 = 60分，封顶60分
    - 浏览次数得分：每次5分，4次封顶20分
    - 最近停留时长得分：20秒 = 20分，封顶20分
    """
    duration_score = min(int(avg_duration * 2), 60)
    view_score = min(view_count * 5, 20)
    recent_score = min(last_duration, 20)

    return duration_score + view_score + recent_score

def update_interest_stats(interest, duration, job_title=None, company=None, city=None):
    """
    更新兴趣对象的统计数据
    返回更新后的interest对象
    """
    # 首次记录
    if interest.view_count == 0:
        interest.view_count = 1
        interest.total_duration = duration
        interest.avg_duration = duration
        interest.last_duration = duration
    else:
        # 更新统计数据
        interest.view_count += 1
        interest.total_duration += duration
        interest.avg_duration = interest.total_duration / interest.view_count
        interest.last_duration = duration

    # 更新职位信息
    if job_title:
        interest.job_title = job_title
    if company:
        interest.company = company
    if city:
        interest.city = city

    # 重新计算兴趣评分
    interest.interest_score = calculate_interest_score(
        interest.avg_duration,
        interest.view_count,
        interest.last_duration
    )

    interest.save()
    return interest

def get_interest_level(score):
    """根据评分获取兴趣等级"""
    if score >= 80:
        return '非常感兴趣'
    elif score >= 60:
        return '比较感兴趣'
    elif score >= 40:
        return '一般感兴趣'
    elif score >= 20:
        return '不太感兴趣'
    else:
        return '不感兴趣'