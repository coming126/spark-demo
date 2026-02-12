from django.db.models import Sum
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from utils.getChartData import *
from predict.goPredict import *
from django.shortcuts import render, redirect
from myApp.models import User, History
from django.contrib import messages
import uuid
import random
import pandas as pd
from datetime import timedelta
from django.utils import timezone

def registry(request):
    if request.method == 'GET':
        return render(request, 'registry.html')

    username = request.POST.get('username')
    email = request.POST.get('email')
    password = request.POST.get('password')
    ckpassword = request.POST.get('ckpassword')

    if not all([username, email, password, ckpassword]):
        messages.error(request, '请填写完整信息')
        return redirect('/myApp/registry/')

    if password != ckpassword:
        messages.error(request, '两次密码不一致')
        return redirect('/myApp/registry/')

    if User.objects.filter(username=username).exists():
        messages.error(request, '用户名已注册')
        return redirect('/myApp/registry/')

    User.objects.create(
        username=username,
        email=email,
        password=password
    )
    messages.success(request, '注册成功，请登录')
    return redirect('/myApp/login/')

def login(request):
    if request.method == 'GET':
        return render(request, 'login.html')

    username = request.POST.get('username')
    password = request.POST.get('password')

    try:
        user = User.objects.get(username=username)

        if user.password == password:
            user.token = str(uuid.uuid4())
            local_now = timezone.localtime(timezone.now())
            user.token_expire_time = local_now + timedelta(hours=2)
            user.save(update_fields=['token', 'token_expire_time'])

            # 核心修复：强制清空旧session，重新创建
            request.session.flush()  # 清空旧session
            request.session['username'] = username
            request.session['token'] = user.token
            # 强制保存session
            request.session.modified = True
            messages.success(request, '登录成功')
            return redirect('/myApp/index/')
        else:
            messages.error(request, '密码错误')
            return redirect('/myApp/login/')
    except User.DoesNotExist:
        messages.error(request, '用户名不存在')
        return redirect('/myApp/login/')
    except Exception as e:
        messages.error(request, '登录失败，请重试')
        return redirect('/myApp/login/')

def forgot(request):
    if request.method == 'GET':
        return render(request, 'forgot.html')

    email = request.POST.get('email', '').strip()
    if not email:
        messages.error(request, '请输入邮箱')
        return redirect('/myApp/forgot/')

    try:
        user = User.objects.get(email=email)
        user.token = str(uuid.uuid4())
        local_now = timezone.localtime(timezone.now())
        user.token_expire_time = local_now + timedelta(hours=2)
        user.save(update_fields=['token', 'token_expire_time'])
        request.session['username'] = user.username
        request.session['token'] = user.token
        messages.success(request, '验证成功，已为你登录')
        return redirect('/myApp/index/')
    except User.DoesNotExist:
        messages.error(request, '该邮箱未注册')
        return redirect('/myApp/forgot/')

def logout(request):
    token = request.session.get('token')
    if token:
        try:
            user = User.objects.get(token=token)
            user.token = None
            user.token_expire_time = None
            user.save(update_fields=['token', 'token_expire_time'])
        except User.DoesNotExist:
            pass
    request.session.clear()
    return redirect('/myApp/login/')

def changePassword(request):
    token = request.session.get('token')
    if not token:
        messages.warning(request, '请先登录')
        return redirect('/myApp/login/')

    local_now = timezone.localtime(timezone.now())
    try:
        user = User.objects.get(token=token)
        expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
        if not expire_time or expire_time <= local_now:
            user.token = None
            user.token_expire_time = None
            user.save(update_fields=['token', 'token_expire_time'])
            request.session.clear()
            messages.error(request, '登录已过期，请重新登录')
            return redirect('/myApp/login/')
    except (User.DoesNotExist, TypeError):
        messages.warning(request, '请先登录')
        return redirect('/myApp/login/')

    if request.method == 'GET':
        current_username = request.session.get('username')
        return render(request, 'changePassword.html', {'userInfo': {'username': current_username}})

    if request.method == 'POST':
        input_username = request.POST.get('username', '').strip()
        new_password = request.POST.get('newPassword', '').strip()
        confirm_password = request.POST.get('ckPassword', '').strip()

        if not all([input_username, new_password, confirm_password]):
            messages.error(request, '用户名、新密码、确认密码均不能为空')
            return redirect('/myApp/changePassword/')

        session_username = request.session.get('username')
        if input_username != session_username:
            messages.error(request, '无权修改其他用户的密码')
            return redirect('/myApp/changePassword/')

        result = changePwd(input_username, new_password, confirm_password)
        if result != 'success':
            messages.error(request, result)
            return redirect('/myApp/changePassword/')

        request.session.flush()
        messages.success(request, '密码修改成功，请重新登录')
        return redirect('/myApp/login/')


def index(request):
    if request.method == 'GET':
        token = request.session.get('token')

        if not token:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        local_now = timezone.localtime(timezone.now())
        try:
            user = User.objects.get(token=token)
            expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
            if not expire_time or expire_time <= local_now:
                user.token = None
                user.token_expire_time = None
                user.save(update_fields=['token', 'token_expire_time'])
                del request.session['token']
                messages.error(request, '登录已过期，请重新登录')
                return redirect('/myApp/login/')
        except User.DoesNotExist:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        averageCityX, averageCityY, salarycategoryData, expSalaryX, expSalaryY1, expSalaryY2, peoplecategoryData, addresssumData, salaryTopData = getIndexData()

        return render(request, 'index.html', {
            'username': user.username,
            'userInfo': user,
            'averageCityX': averageCityX,
            'averageCityY': averageCityY,
            'salarycategoryData': salarycategoryData,
            'expSalaryX': expSalaryX,
            'expSalaryY1': expSalaryY1,
            'expSalaryY2': expSalaryY2,
            'peoplecategoryData': peoplecategoryData,
            'addresssumData': addresssumData,
            'salaryTopData': salaryTopData,
        })

def educationChar(request):
    if request.method == 'GET':
        token = request.session.get('token')
        if not token:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        local_now = timezone.localtime(timezone.now())
        try:
            user = User.objects.get(token=token)
            expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
            if not expire_time or expire_time <= local_now:
                user.token = None
                user.token_expire_time = None
                user.save(update_fields=['token', 'token_expire_time'])
                request.session.clear()
                return redirect('/myApp/login/')
        except User.DoesNotExist:
            return redirect('/myApp/login/')

        averageExperienceList = getaverageExperience()
        rows = averageExperienceList.select("workExperience", "avg_max_salary", "count").collect()
        averageExperienceX = [row.workExperience for row in rows]
        averageExperienceY1 = [row.avg_max_salary for row in rows]
        averageExperienceY2 = [row['count'] for row in rows]

        educationCountList = geteducationCount()
        rows = educationCountList.select("education", "count").collect()
        educationCountData = [{"name": row.education, "value": row['count']} for row in rows]

        return render(request, 'educationChar.html', {
            'userInfo': user,
            'averageExperienceX': averageExperienceX,
            'averageExperienceY1': averageExperienceY1,
            'averageExperienceY2': averageExperienceY2,
            'educationCountData': educationCountData,
        })

def salaryChar(request):
    if request.method == 'GET':
        token = request.session.get('token')
        if not token:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        local_now = timezone.localtime(timezone.now())
        try:
            user = User.objects.get(token=token)
            expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
            if not expire_time or expire_time <= local_now:
                user.token = None
                user.token_expire_time = None
                user.save(update_fields=['token', 'token_expire_time'])
                request.session.clear()
                return redirect('/myApp/login/')
        except User.DoesNotExist:
            return redirect('/myApp/login/')

        typeSalaryList = gettypeSalary()
        rows = typeSalaryList.select("type", "0-5000", "5001-7000", "7001-10000", "10001-20000", "20000以上").collect()
        typeSalaryX = [row.type for row in rows]
        typeSalaryY1 = list(rows[0][1:])
        typeSalaryY2 = list(rows[1][1:])
        typeSalaryY3 = list(rows[2][1:])
        typeSalaryY4 = list(rows[3][1:])
        typeSalaryY5 = list(rows[4][1:])
        typeSalaryY6 = list(rows[5][1:])
        typeSalaryY7 = list(rows[6][1:])
        typeSalaryY8 = list(rows[7][1:])
        typeSalaryY9 = list(rows[8][1:])
        typeSalaryY10 = list(rows[9][1:])

        averageTypeList = getaverageType()
        rows = averageTypeList.select("type", "avg_max_salary").collect()
        averageTypeData = [{"name": row.type, "value": row['avg_max_salary']} for row in rows]

        citySalaryList = getcitySalary()
        rows = citySalaryList.select("city", "0-5000", "5001-7000", "7001-10000", "10001-20000", "20000以上").collect()
        citySalaryX = [row.city for row in rows]
        citySalaryY1 = [row["0-5000"] for row in rows]
        citySalaryY2 = [row["5001-7000"] for row in rows]
        citySalaryY3 = [row["7001-10000"] for row in rows]
        citySalaryY4 = [row["10001-20000"] for row in rows]
        citySalaryY5 = [row["20000以上"] for row in rows]

        return render(request, 'salaryChar.html', {
            'userInfo': user,
            'typeSalaryX': typeSalaryX,
            'typeSalaryY1': typeSalaryY1,
            'typeSalaryY2': typeSalaryY2,
            'typeSalaryY3': typeSalaryY3,
            'typeSalaryY4': typeSalaryY4,
            'typeSalaryY5': typeSalaryY5,
            'typeSalaryY6': typeSalaryY6,
            'typeSalaryY7': typeSalaryY7,
            'typeSalaryY8': typeSalaryY8,
            'typeSalaryY9': typeSalaryY9,
            'typeSalaryY10': typeSalaryY10,
            'averageTypeData': averageTypeData,
            'citySalaryX': citySalaryX,
            'citySalaryY1': citySalaryY1,
            'citySalaryY2': citySalaryY2,
            'citySalaryY3': citySalaryY3,
            'citySalaryY4': citySalaryY4,
            'citySalaryY5': citySalaryY5,
        })

def industryChar(request):
    if request.method == 'GET':
        token = request.session.get('token')
        if not token:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        local_now = timezone.localtime(timezone.now())
        try:
            user = User.objects.get(token=token)
            expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
            if not expire_time or expire_time <= local_now:
                user.token = None
                user.token_expire_time = None
                user.save(update_fields=['token', 'token_expire_time'])
                request.session.clear()
                return redirect('/myApp/login/')
        except User.DoesNotExist:
            return redirect('/myApp/login/')

        typeCountList = gettypeCount()
        rows = typeCountList.select("type", "count").collect()
        typeCountX = [row.type for row in rows]
        typeCountY = [row['count'] for row in rows]

        typeMaxList = gettypeMax()
        rows = typeMaxList.select("type", "max_salary").collect()
        typeMaxData = [{"name": row.type, "value": row['max_salary']} for row in rows]

        return render(request, 'industryChar.html', {
            'userInfo': user,
            'typeCountX': typeCountX,
            'typeCountY': typeCountY,
            'typeMaxData': typeMaxData,
        })

def cityChar(request):
    if request.method == 'GET':
        token = request.session.get('token')
        if not token:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        local_now = timezone.localtime(timezone.now())
        try:
            user = User.objects.get(token=token)
            expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
            if not expire_time or expire_time <= local_now:
                user.token = None
                user.token_expire_time = None
                user.save(update_fields=['token', 'token_expire_time'])
                request.session.clear()
                return redirect('/myApp/login/')
        except User.DoesNotExist:
            return redirect('/myApp/login/')

        citySalaryList = getcitySalary()
        citySalaryList.createOrReplaceTempView("citySalary")
        rows1 = citySalaryList.select("city", "0-5000", "5001-7000", "7001-10000", "10001-20000", "20000以上").collect()
        cityPeopleList = getcityPeople()
        cityPeopleList.createOrReplaceTempView("cityPeople")
        selectList = [rows.city for rows in rows1]
        defaultcity = request.GET.get('city') or '北京'

        citySalaryX = ["0-5000", "5001-7000", "7001-10000", "10001-20000", "20000以上"]
        citySalaryY = list(spark.sql(f"select * from citySalary where city = '{defaultcity}'").collect()[0])[1:]
        cityPeopleData = list(spark.sql(f"select * from cityPeople where city = '{defaultcity}'").collect()[0])[1:]
        cityPeopleReal = [
            {'name': '0-15人', 'value': cityPeopleData[0]},
            {'name': '15-50人', 'value': cityPeopleData[1]},
            {'name': '50-150人', 'value': cityPeopleData[2]},
            {'name': '150-500人', 'value': cityPeopleData[3]},
            {'name': '500-2000人', 'value': cityPeopleData[4]},
            {'name': '2000以上', 'value': cityPeopleData[5]},
        ]
        return render(request, 'cityChar.html', {
            'userInfo': user,
            'selectList': selectList,
            'defaultcity': defaultcity,
            'cityPeopleReal': cityPeopleReal,
            'citySalaryX': citySalaryX,
            'citySalaryY': citySalaryY,
        })

@never_cache
def tableData(request):
    token = request.session.get('token')
    if not token:
        return redirect('/myApp/login/')

    local_now = timezone.localtime(timezone.now())
    try:
        user = User.objects.get(token=token)
        expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
        if not expire_time or expire_time <= local_now:
            user.token = None
            user.token_expire_time = None
            user.save(update_fields=['token', 'token_expire_time'])
            request.session.clear()
            return redirect('/myApp/login/')
    except User.DoesNotExist:
        return redirect('/myApp/login/')

    user_collected_jobs = list(History.objects.filter(user=user).values_list('jobId', flat=True))
    user_collected_jobs = [int(job_id) for job_id in user_collected_jobs]

    tableList = getjobData()
    rows = tableList.select("*").collect()
    tableData = [row.asDict() for row in rows]

    for job in tableData:
        job['is_collected'] = job['id'] in user_collected_jobs

    return render(request, 'tableData.html', {
        'userInfo': user,
        'tableData': tableData,
        'user_collected_jobs': user_collected_jobs
    })

def addHistory(request, jobId):
    token = request.session.get('token')
    if not token:
        return JsonResponse({'success': False, 'error': '未登录'}, status=401)

    try:
        user = User.objects.get(token=token)
    except User.DoesNotExist:
        return JsonResponse({'success': False, 'error': '未登录'}, status=401)

    try:
        data = History.objects.get(user=user, jobId=jobId)
        data.delete()
        is_collected = False
    except History.DoesNotExist:
        History.objects.create(
            user=user,
            jobId=jobId,
            count=1
        )
        is_collected = True

    return JsonResponse({
        'success': True,
        'is_collected': is_collected
    })

def collectData(request):
    if request.method == 'GET':
        token = request.session.get('token')
        if not token:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        local_now = timezone.localtime(timezone.now())
        try:
            user = User.objects.get(token=token)
            expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
            if not expire_time or expire_time <= local_now:
                user.token = None
                user.token_expire_time = None
                user.save(update_fields=['token', 'token_expire_time'])
                request.session.clear()
                return redirect('/myApp/login/')
        except User.DoesNotExist:
            return redirect('/myApp/login/')

        jobList = getUserHistory(user)
        return render(request, 'collectData.html', {
            'userInfo': user,
            'jobList': jobList,
        })

def delHistory(request, jobId):
    token = request.session.get('token')
    if not token:
        return redirect('/myApp/login/')

    try:
        user = User.objects.get(token=token)
    except User.DoesNotExist:
        return redirect('/myApp/login/')

    data = History.objects.get(jobId=jobId, user=user)
    data.delete()
    return redirect('/myApp/collectData/')

def userData(request):
    if request.method == 'GET':
        token = request.session.get('token')
        if not token:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        local_now = timezone.localtime(timezone.now())
        try:
            user = User.objects.get(token=token)
            expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
            if not expire_time or expire_time <= local_now:
                user.token = None
                user.token_expire_time = None
                user.save(update_fields=['token', 'token_expire_time'])
                request.session.clear()
                return redirect('/myApp/login/')
        except User.DoesNotExist:
            return redirect('/myApp/login/')

        favorite_count = History.objects.filter(user_id=user.id).aggregate(Sum('count'))['count__sum']
        return render(request, 'userData.html', {
            'userInfo': user,
            'favorite_count': favorite_count,
        })

def wordCloud(request):
    if request.method == 'GET':
        token = request.session.get('token')
        if not token:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        local_now = timezone.localtime(timezone.now())
        try:
            user = User.objects.get(token=token)
            expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
            if not expire_time or expire_time <= local_now:
                user.token = None
                user.token_expire_time = None
                user.save(update_fields=['token', 'token_expire_time'])
                request.session.clear()
                return redirect('/myApp/login/')
        except User.DoesNotExist:
            return redirect('/myApp/login/')

        return render(request, 'wordCloud.html', {
            'userInfo': user,
        })

def recommendPage(request):
    if request.method == 'GET':
        token = request.session.get('token')
        if not token:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        local_now = timezone.localtime(timezone.now())
        try:
            user = User.objects.get(token=token)
            expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
            if not expire_time or expire_time <= local_now:
                user.token = None
                user.token_expire_time = None
                user.save(update_fields=['token', 'token_expire_time'])
                request.session.clear()
                return redirect('/myApp/login/')
        except User.DoesNotExist:
            return redirect('/myApp/login/')

        recommendList = hybrid_recommend(user)

        collected_job_ids = list(History.objects.filter(user=user).values_list('jobId', flat=True))

        filtered_recommend_list = [job for job in recommendList if job[13] not in collected_job_ids]

        if len(filtered_recommend_list) > 12:
            final_recommend_list = random.sample(filtered_recommend_list, 9)
        else:
            final_recommend_list = filtered_recommend_list[:9]

    return render(request, 'recommendPage.html', {
        'userInfo': user,
        'recommendList': final_recommend_list,
    })

def popularChar(request):
    if request.method == 'GET':
        token = request.session.get('token')
        if not token:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        local_now = timezone.localtime(timezone.now())
        try:
            user = User.objects.get(token=token)
            expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
            if not expire_time or expire_time <= local_now:
                user.token = None
                user.token_expire_time = None
                user.save(update_fields=['token', 'token_expire_time'])
                request.session.clear()
                return redirect('/myApp/login/')
        except User.DoesNotExist:
            return redirect('/myApp/login/')

        recommendList = hybrid_recommend(user)
        city_counts = []
        job_counts = []

        if recommendList:
            cities = []
            for item in recommendList:
                city = item[12].strip()
                cities.append(city)

            if cities:
                city_series = pd.Series(cities).value_counts()
                city_counts = [
                    {'name': name, 'count': count}
                    for name, count in city_series.items()
                ]

            titles = []
            for item in recommendList:
                title = item[1].strip()
                titles.append(title)

            if titles:
                job_series = pd.Series(titles).value_counts()
                job_counts = [
                    {'name': name, 'count': count}
                    for name, count in job_series.items()
                ]

        return render(request, 'popular.html', {
            'userInfo': user,
            'city_counts': city_counts,
            'job_counts': job_counts
        })

def predict(request):
    if request.method == 'GET':
        token = request.session.get('token')
        if not token:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        local_now = timezone.localtime(timezone.now())
        try:
            user = User.objects.get(token=token)
            expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
            if not expire_time or expire_time <= local_now:
                user.token = None
                user.token_expire_time = None
                user.save(update_fields=['token', 'token_expire_time'])
                request.session.clear()
                return redirect('/myApp/login/')
        except User.DoesNotExist:
            return redirect('/myApp/login/')

        jobData = getjobData()
        jobdataList = list(jobData.select("*").collect())
        titleList = list(set(x[1] for x in jobdataList))
        cityList = list(set(x[12] for x in jobdataList))
        expList = list(set(x[5] for x in jobdataList))
        eduList = list(set(x[6] for x in jobdataList))
        tagList = list(set(x[7] for x in jobdataList))
        sizeList = list(set(x[8] for x in jobdataList))
        return render(request, 'predict.html', {
            'userInfo': user,
            'titleList': titleList,
            'cityList': cityList,
            'expList': expList,
            'eduList': eduList,
            'sizeList': sizeList,
            'tagList': tagList,
        })
    else:
        token = request.session.get('token')
        if not token:
            return redirect('/myApp/login/')

        try:
            user = User.objects.get(token=token)
        except User.DoesNotExist:
            return redirect('/myApp/login/')

        jobData = getjobData()
        jobdataList = list(jobData.select("*").collect())
        titleList = list(set(x[1] for x in jobdataList))
        cityList = list(set(x[12] for x in jobdataList))
        expList = list(set(x[5] for x in jobdataList))
        eduList = list(set(x[6] for x in jobdataList))
        tagList = list(set(x[7] for x in jobdataList))
        sizeList = list(set(x[8] for x in jobdataList))

        defaultTitle = request.POST.get('title')
        defaultCity = request.POST.get('city')
        defaultExp = request.POST.get('workExperience')
        defaultEdu = request.POST.get('education')
        defaultSize = request.POST.get('companySize')
        defaultTag = request.POST.get('tag')

        predicted_salary = predict_salary_xgboost(
            title=defaultTitle,
            city=defaultCity,
            workExperience=defaultExp,
            education=defaultEdu,
            companyPeople=defaultSize,
            totalTag=defaultTag
        )
        salary = round(predicted_salary)
        return render(request, 'predict.html', {
            'userInfo': user,
            'titleList': titleList,
            'cityList': cityList,
            'expList': expList,
            'eduList': eduList,
            'sizeList': sizeList,
            'tagList': tagList,
            'defaultTitle': defaultTitle,
            'defaultCity': defaultCity,
            'defaultExp': defaultExp,
            'defaultEdu': defaultEdu,
            'defaultSize': defaultSize,
            'defaultTag': defaultTag,
            'predicted_salary': salary
        })

def modelChar(request):
    if request.method == 'GET':
        token = request.session.get('token')
        if not token:
            messages.error(request, '请先登录')
            return redirect('/myApp/login/')

        local_now = timezone.localtime(timezone.now())
        try:
            user = User.objects.get(token=token)
            expire_time = timezone.localtime(user.token_expire_time) if user.token_expire_time else None
            if not expire_time or expire_time <= local_now:
                user.token = None
                user.token_expire_time = None
                user.save(update_fields=['token', 'token_expire_time'])
                request.session.clear()
                return redirect('/myApp/login/')
        except User.DoesNotExist:
            return redirect('/myApp/login/')

        return render(request, 'model.html', {
            'userInfo': user,
        })