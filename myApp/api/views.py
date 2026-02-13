import json
import random
import uuid
from datetime import timedelta
from django.db.models import Count, Sum, Avg
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from utils.getChartData import *
from predict.goPredict import *
from myApp.models import *

# ======================== 注册 ========================
@csrf_exempt
def register_api(request):
    """注册API接口"""
    if request.method == 'POST':
        try:
            # 支持JSON和form-data两种格式
            try:
                data = json.loads(request.body)
            except:
                data = request.POST

            username = data.get('username')
            email = data.get('email')
            password = data.get('password')
            ckpassword = data.get('ckpassword')

            # 校验
            if not all([username, email, password, ckpassword]):
                return JsonResponse({'error': '请填写完整信息'}, status=400)

            if password != ckpassword:
                return JsonResponse({'error': '两次密码不一致'}, status=400)

            if User.objects.filter(username=username).exists():
                return JsonResponse({'error': '用户名已注册'}, status=400)

            # 创建用户
            user = User.objects.create(
                username=username,
                email=email,
                password=password  # 明文存储
            )

            # 注册成功后自动登录（生成Token）
            token = str(uuid.uuid4())
            expire_time = timezone.now() + timedelta(hours=2)
            user.token = token
            user.token_expire_time = expire_time
            user.save()

            return JsonResponse({
                'success': True,
                'message': '注册成功',
                'token': token,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                }
            })

        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持POST请求'}, status=405)

# ======================== 登录 ========================
@csrf_exempt
def login_api(request):
    """登录API接口"""
    if request.method == 'POST':
        try:
            # 解析请求数据
            try:
                data = json.loads(request.body)
            except:
                data = request.POST

            username = data.get('username')
            password = data.get('password')

            # 基础校验
            if not username or not password:
                return JsonResponse({'error': '用户名和密码不能为空'}, status=400)

            # 验证用户
            try:
                user = User.objects.get(username=username)
                if user.password == password:
                    # 1. 生成 Token 和过期时间（2小时）
                    token = str(uuid.uuid4())
                    expire_time = timezone.now() + timedelta(hours=2)

                    # 2. 保存到数据库
                    user.token = token
                    user.token_expire_time = expire_time
                    user.save()

                    # 3. 返回数据（包含 Token 和用户信息）
                    return JsonResponse({
                        'success': True,
                        'message': '登录成功',
                        'token': token,          # 用于验证
                        'userInfo': {             # 用于前端展示
                            'id': user.id,
                            'username': user.username,
                            'email': user.email
                        }
                    })
                else:
                    return JsonResponse({'error': '密码错误'}, status=400)
            except User.DoesNotExist:
                return JsonResponse({'error': '用户名不存在'}, status=400)

        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持POST请求'}, status=405)

# ======================== 忘记密码 ========================
@csrf_exempt
def forgot_api(request):
    """忘记密码API接口 """
    if request.method == 'POST':
        try:
            try:
                data = json.loads(request.body)
            except:
                data = request.POST

            email = data.get('email', '').strip()
            if not email:
                return JsonResponse({'error': '请输入邮箱'}, status=400)

            try:
                user = User.objects.get(email=email)
                # 验证成功后生成Token登录
                token = str(uuid.uuid4())
                expire_time = timezone.now() + timedelta(hours=2)
                user.token = token
                user.token_expire_time = expire_time
                user.save()

                return JsonResponse({
                    'success': True,
                    'message': '验证成功，已为你登录',
                    'token': token,
                    'userInfo': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email
                    }
                })
            except User.DoesNotExist:
                return JsonResponse({'error': '该邮箱未注册'}, status=400)

        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持POST请求'}, status=405)

# ======================== 退出 ========================
@csrf_exempt
def logout_api(request):
    """退出登录API接口"""
    if request.method == 'POST':
        try:
            # 从请求头获取token
            token = request.headers.get('Authorization')
            if token:
                try:
                    user = User.objects.get(token=token)
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                except User.DoesNotExist:
                    pass
            return JsonResponse({'success': True, 'message': '已退出登录'})
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持POST请求'}, status=405)

# ======================== 修改密码 ========================
@csrf_exempt
def change_password_api(request):
    """修改密码API接口"""
    if request.method == 'POST':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            # 解析数据
            try:
                data = json.loads(request.body)
            except:
                data = request.POST

            input_username = data.get('username', '').strip()
            new_password = data.get('newPassword', '').strip()
            confirm_password = data.get('ckPassword', '').strip()

            if not all([input_username, new_password, confirm_password]):
                return JsonResponse({'error': '用户名、新密码、确认密码均不能为空'}, status=400)

            if input_username != user.username:
                return JsonResponse({'error': '无权修改其他用户的密码'}, status=403)

            if new_password != confirm_password:
                return JsonResponse({'error': '两次输入的新密码不一致'}, status=400)

            # 更新密码并清除Token（强制重新登录）
            user.password = new_password
            user.token = None
            user.token_expire_time = None
            user.save()

            return JsonResponse({'success': True, 'message': '密码修改成功，请重新登录'})

        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持POST请求'}, status=405)

# ======================== 检查登录状态 ========================
@csrf_exempt
def check_auth_api(request):
    """检查登录状态API接口"""
    if request.method == 'GET':
        try:
            # 1. 从请求头获取 token
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'authenticated': False})

            # 2. 当前时间
            now = timezone.now()

            # 3. 查找用户
            try:
                user = User.objects.get(token=token)

                # 4. 检查是否过期
                if user.token_expire_time and user.token_expire_time > now:
                    return JsonResponse({'authenticated': True})
                else:
                    # 过期了，清空 token
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'authenticated': False})

            except User.DoesNotExist:
                return JsonResponse({'authenticated': False})

        except Exception as e:
            print("check_auth_api 错误：", str(e))  # 打印错误日志
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 首页数据 ========================

def index_api(request):
    """获取首页图表数据API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            # 获取数据
            averageCityX, averageCityY, salarycategoryData, expSalaryX, expSalaryY1, expSalaryY2, peoplecategoryData, addresssumData, salaryTopData = getIndexData()

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': {
                    'averageCityX': averageCityX,
                    'averageCityY': averageCityY,
                    'salarycategoryData': salarycategoryData,
                    'expSalaryX': expSalaryX,
                    'expSalaryY1': expSalaryY1,
                    'expSalaryY2': expSalaryY2,
                    'peoplecategoryData': peoplecategoryData,
                    'addresssumData': addresssumData,
                    'salaryTopData': salaryTopData
                }
            })
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 学历图表数据 ========================
def education_chart_api(request):
    """获取学历相关图表数据API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            averageExperienceList = getaverageExperience()
            rows = averageExperienceList.select("workExperience", "avg_max_salary", "count").collect()
            averageExperienceX = [row.workExperience for row in rows]
            averageExperienceY1 = [row.avg_max_salary for row in rows]
            averageExperienceY2 = [row['count'] for row in rows]

            educationCountList = geteducationCount()
            rows = educationCountList.select("education", "count").collect()
            educationCountData = [{"name": row.education, "value": row['count']} for row in rows]

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': {
                    'averageExperienceX': averageExperienceX,
                    'averageExperienceY1': averageExperienceY1,
                    'averageExperienceY2': averageExperienceY2,
                    'educationCountData': educationCountData
                }
            })
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 薪资图表数据 ========================
def salary_chart_api(request):
    """获取薪资相关图表数据API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            typeSalaryList = gettypeSalary()
            rows = typeSalaryList.select("type", "0-5000", "5001-7000", "7001-10000", "10001-20000", "20000以上").collect()
            typeSalaryX = [row.type for row in rows]
            typeSalaryData = [list(row[1:]) for row in rows]

            averageTypeList = getaverageType()
            rows = averageTypeList.select("type", "avg_max_salary").collect()
            averageTypeData = [{"name": row.type, "value": row['avg_max_salary']} for row in rows]

            citySalaryList = getcitySalary()
            rows = citySalaryList.select("city", "0-5000", "5001-7000", "7001-10000", "10001-20000", "20000以上").collect()
            citySalaryX = [row.city for row in rows]
            citySalaryData = [
                [row["0-5000"] for row in rows],
                [row["5001-7000"] for row in rows],
                [row["7001-10000"] for row in rows],
                [row["10001-20000"] for row in rows],
                [row["20000以上"] for row in rows]
            ]

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': {
                    'typeSalaryX': typeSalaryX,
                    'typeSalaryData': typeSalaryData,
                    'averageTypeData': averageTypeData,
                    'citySalaryX': citySalaryX,
                    'citySalaryData': citySalaryData
                }
            })
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 行业图表数据 ========================
def industry_chart_api(request):
    """获取行业相关图表数据API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            typeCountList = gettypeCount()
            rows = typeCountList.select("type", "count").collect()
            typeCountX = [row.type for row in rows]
            typeCountY = [row['count'] for row in rows]

            typeMaxList = gettypeMax()
            rows = typeMaxList.select("type", "max_salary").collect()
            typeMaxData = [{"name": row.type, "value": row['max_salary']} for row in rows]

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': {
                    'typeCountX': typeCountX,
                    'typeCountY': typeCountY,
                    'typeMaxData': typeMaxData
                }
            })
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 城市图表数据 ========================
def city_chart_api(request):
    """获取城市相关图表数据API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            city = request.GET.get('city', '北京')

            citySalaryList = getcitySalary()
            citySalaryList.createOrReplaceTempView("citySalary")
            cityPeopleList = getcityPeople()
            cityPeopleList.createOrReplaceTempView("cityPeople")

            salary_row = spark.sql(f"SELECT * FROM citySalary WHERE city = '{city}'").collect()
            people_row = spark.sql(f"SELECT * FROM cityPeople WHERE city = '{city}'").collect()

            if not salary_row or not people_row:
                return JsonResponse({'error': '未找到该城市数据'}, status=404)

            citySalaryX = ["0-5000", "5001-7000", "7001-10000", "10001-20000", "20000以上"]
            citySalaryY = list(salary_row[0])[1:]
            cityPeopleData = list(people_row[0])[1:]
            cityPeopleReal = [
                {'name': '0-15人', 'value': cityPeopleData[0]},
                {'name': '15-50人', 'value': cityPeopleData[1]},
                {'name': '50-150人', 'value': cityPeopleData[2]},
                {'name': '150-500人', 'value': cityPeopleData[3]},
                {'name': '500-2000人', 'value': cityPeopleData[4]},
                {'name': '2000以上', 'value': cityPeopleData[5]},
            ]

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': {
                    'city': city,
                    'cityPeopleReal': cityPeopleReal,
                    'citySalaryX': citySalaryX,
                    'citySalaryY': citySalaryY
                }
            },json_dumps_params={'ensure_ascii': False})
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 职位列表数据 ========================
def table_data_api(request):
    """获取职位列表数据（含收藏状态）API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            # 修复1：获取收藏的jobId并统一转为字符串（兼容varchar类型）
            # values_list返回的是QuerySet，先转为列表，再统一转字符串
            collected_job_ids_str = [
                str(job_id) for job_id in
                History.objects.filter(user=user).values_list('jobId', flat=True)
            ]
            # 优化：转为集合，提升in判断的效率（数据量大时更明显）
            collected_job_ids_set = set(collected_job_ids_str)

            # 获取职位列表数据
            tableList = getjobData()
            rows = tableList.select("*").collect()
            tableData = [row.asDict() for row in rows]

            # 修复2：将职位id转为字符串后再判断是否在收藏列表中
            for job in tableData:
                # 确保job['id']转为字符串，和收藏表的varchar类型匹配
                job_id_str = str(job['id'])
                job['is_collected'] = job_id_str in collected_job_ids_set

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': tableData
            })
        except Exception as e:
            # 优化：打印详细异常信息，方便调试
            import traceback
            traceback.print_exc()
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 收藏职位 ========================
@csrf_exempt
def add_history_api(request):
    """收藏职位API（POST）"""
    if request.method == 'POST':
        try:
            # 1. Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            try:
                import json
                request_data = json.loads(request.body)
                jobId = request_data.get('jobId') or request_data.get('job_id')
            except:
                jobId = request.POST.get('jobId') or request.POST.get('job_id')

            if jobId is None or jobId == '':
                return JsonResponse({'error': '职位ID不能为空'}, status=400)

            try:
                jobId_str = str(jobId).strip()
                int(jobId_str)
            except:
                return JsonResponse({'error': '无效的职位ID（必须为数字）'}, status=400)

            if History.objects.filter(user=user, jobId=jobId_str).exists():
                return JsonResponse({
                    'success': False,
                    'error': '该职位已收藏',
                    'is_collected': True
                }, status=400)

            History.objects.create(user=user, jobId=jobId_str, count=1)

            return JsonResponse({
                'success': True,
                'is_collected': True,
                'message': '收藏成功'
            })

        except Exception as e:
            import traceback
            traceback.print_exc()
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持POST请求'}, status=405)

# ======================== 取消收藏 ========================
@csrf_exempt
def del_history_api(request):
    """取消收藏职位API"""
    if request.method != 'POST':
        return JsonResponse({'error': '只支持POST请求'}, status=405)

    try:
        # 1. Token验证
        token = request.headers.get('Authorization')
        if not token:
            return JsonResponse({'error': '请先登录'}, status=401)

        now = timezone.now()
        try:
            user = User.objects.get(token=token)
            if not user.token_expire_time or user.token_expire_time <= now:
                user.token = None
                user.token_expire_time = None
                user.save()
                return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
        except User.DoesNotExist:
            return JsonResponse({'error': '请先登录'}, status=401)

        # 2. 获取jobId（只支持JSON格式）
        try:
            request_data = json.loads(request.body)
            jobId = request_data.get('jobId')
        except:
            return JsonResponse({'error': '请求格式错误，需要JSON'}, status=400)

        # 3. 校验jobId
        if not jobId:
            return JsonResponse({'error': '职位ID不能为空'}, status=400)

        try:
            jobId_str = str(jobId).strip()
            int(jobId_str)  # 验证是数字
        except:
            return JsonResponse({'error': '无效的职位ID（必须为数字）'}, status=400)

        # 4. 删除收藏记录
        delete_count, _ = History.objects.filter(user=user, jobId=jobId_str).delete()

        if delete_count > 0:
            return JsonResponse({
                'success': True,
                'is_collected': False,
                'message': '取消收藏成功'
            })
        else:
            return JsonResponse({
                'success': False,
                'error': '该职位未收藏',
                'is_collected': False
            }, status=400)

    except Exception as e:
        return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

# ======================== 我的收藏 ========================
def collect_data_api(request):
    """获取我的收藏列表API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            jobList = getUserHistory(user)

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': jobList
            })
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 用户信息 ========================
def user_data_api(request):
    """获取用户信息和收藏统计API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            favorite_count = History.objects.filter(user=user).count()

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'create_time':user.create_time,
                },
                'data': {
                    'favorite_count': favorite_count or 0
                }
            })
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 兴趣评分 ========================
@csrf_exempt
def record_interest_api(request):
    """记录用户兴趣API - 记录职位停留时间和兴趣度"""
    if request.method == 'POST':
        try:
            # Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            # 解析请求数据
            try:
                data = json.loads(request.body)
            except:
                data = request.POST

            # 获取职位信息
            job_id = data.get('job_id')
            job_title = data.get('job_title')
            company = data.get('company', '')
            city = data.get('city', '')
            duration = int(data.get('duration', 0))

            if not job_id or not job_title:
                return JsonResponse({'error': '职位ID和职位名称不能为空'}, status=400)

            if duration <= 0:
                return JsonResponse({'error': '停留时长必须大于0'}, status=400)

            # 获取或创建兴趣记录
            interest, created = UserInterest.objects.get_or_create(
                user=user,
                job_id=job_id,
                defaults={
                    'job_title': job_title,
                    'company': company,
                    'city': city,
                    'view_count': 0,
                    'total_duration': 0,
                    'avg_duration': 0,
                    'last_duration': 0,
                    'interest_score': 0
                }
            )

            # 使用封装的函数更新统计数据
            interest = update_interest_stats(
                interest,
                duration,
                job_title,
                company,
                city
            )

            # 获取兴趣等级
            interest_level = get_interest_level(interest.interest_score)

            return JsonResponse({
                'success': True,
                'message': '记录成功',
                'data': {
                    'interest_score': interest.interest_score,
                    'interest_level': interest_level,
                    'view_count': interest.view_count,
                    'avg_duration': round(interest.avg_duration, 1)
                }
            })

        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持POST请求'}, status=405)

# ======================== 用户兴趣 ========================
def user_interest_api(request):
    """获取用户兴趣分析API"""
    if request.method == 'GET':
        try:
            # Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            # 1. 总体统计
            total_stats = UserInterest.objects.filter(user=user).aggregate(
                total_jobs=Count('id'),
                total_views=Sum('view_count'),
                avg_interest=Avg('interest_score'),
                total_time=Sum('total_duration')
            )

            # 2. 兴趣最高的职位（前10个）
            top_interests = UserInterest.objects.filter(
                user=user
            ).order_by('-interest_score')[:10].values(
                'job_title', 'company', 'city', 'view_count',
                'avg_duration', 'interest_score', 'last_view_time'
            )

            # 为每个职位添加兴趣等级
            top_list = []
            for item in top_interests:
                item['interest_level'] = get_interest_level(item['interest_score'])
                top_list.append(item)

            # 3. 城市偏好
            city_preference = UserInterest.objects.filter(
                user=user,
                city__isnull=False
            ).exclude(
                city=''
            ).values('city').annotate(
                avg_interest=Avg('interest_score'),
                job_count=Count('id'),
                total_views=Sum('view_count')
            ).order_by('-avg_interest')[:5]

            # 4. 公司偏好
            company_preference = UserInterest.objects.filter(
                user=user,
                company__isnull=False
            ).exclude(
                company=''
            ).values('company').annotate(
                avg_interest=Avg('interest_score'),
                job_count=Count('id'),
                total_views=Sum('view_count')
            ).order_by('-avg_interest')[:5]

            # 5. 收藏数量
            favorite_count = History.objects.filter(user=user).count()

            return JsonResponse({
                'success': True,
                'data': {
                    'summary': {
                        'total_jobs': total_stats['total_jobs'] or 0,
                        'total_views': total_stats['total_views'] or 0,
                        'avg_interest': round(total_stats['avg_interest'] or 0, 1),
                        'total_time': total_stats['total_time'] or 0,
                        'favorite_count': favorite_count
                    },
                    'top_interests': top_list,
                    'city_preference': [
                        {
                            'city': item['city'],
                            'avg_interest': round(item['avg_interest'], 1),
                            'job_count': item['job_count'],
                            'total_views': item['total_views']
                        }
                        for item in city_preference
                    ],
                    'company_preference': [
                        {
                            'company': item['company'],
                            'avg_interest': round(item['avg_interest'], 1),
                            'job_count': item['job_count'],
                            'total_views': item['total_views']
                        }
                        for item in company_preference
                    ]
                }
            })

        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 词云页面 ========================
def word_cloud_api(request):
    """词云页面数据API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': {
                    'industryCloud': '/static/wordCloud/titleCloud.png',
                    'workTagCloud': '/static/wordCloud/workTagCloud.png',
                    'welfareCloud': '/static/wordCloud/welfareCloud.png',
                    'updateTime': timezone.now().strftime('%Y-%m-%d %H:%M:%S')
                }
            })
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 推荐页面 ========================
def recommend_page_api(request):
    """获取推荐职位列表API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            recommendList = hybrid_recommend(user)
            collected_job_ids = list(History.objects.filter(user=user).values_list('jobId', flat=True))
            filtered_recommend_list = [job for job in recommendList if job[13] not in collected_job_ids]

            if len(filtered_recommend_list) > 12:
                final_recommend_list = random.sample(filtered_recommend_list, 9)
            else:
                final_recommend_list = filtered_recommend_list[:9]

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': final_recommend_list
            })
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 热门图表 ========================
def popular_chart_api(request):
    """获取热门统计数据API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            recommendList = hybrid_recommend(user)
            city_counts = []
            job_counts = []

            if recommendList:
                cities = [item[12].strip() for item in recommendList]
                city_series = pd.Series(cities).value_counts()
                city_counts = [{'name': name, 'count': count} for name, count in city_series.items()]

                titles = [item[1].strip() for item in recommendList]
                job_series = pd.Series(titles).value_counts()
                job_counts = [{'name': name, 'count': count} for name, count in job_series.items()]

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': {
                    'city_counts': city_counts,
                    'job_counts': job_counts
                }
            })
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)

# ======================== 薪资预测 ========================
@csrf_exempt
def predict_api(request):
    """薪资预测API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            jobData = getjobData()
            jobdataList = list(jobData.select("*").collect())
            titleList = sorted(list(set(x[1] for x in jobdataList)))
            cityList = sorted(list(set(x[12] for x in jobdataList)))
            expList = sorted(list(set(x[5] for x in jobdataList)))
            eduList = sorted(list(set(x[6] for x in jobdataList)))
            tagList = sorted(list(set(x[7] for x in jobdataList)))
            sizeList = sorted(list(set(x[8] for x in jobdataList)))

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': {
                    'titleList': titleList,
                    'cityList': cityList,
                    'expList': expList,
                    'eduList': eduList,
                    'sizeList': sizeList,
                    'tagList': tagList
                }
            })
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    if request.method == 'POST':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            try:
                data = json.loads(request.body)
            except:
                data = request.POST

            defaultTitle = data.get('title')
            defaultCity = data.get('city')
            defaultExp = data.get('workExperience')
            defaultEdu = data.get('education')
            defaultSize = data.get('companySize')
            defaultTag = data.get('tag')

            if not all([defaultTitle, defaultCity, defaultExp, defaultEdu, defaultSize, defaultTag]):
                return JsonResponse({'error': '请选择所有预测条件'}, status=400)

            predicted_salary = predict_salary_xgboost(
                title=defaultTitle,
                city=defaultCity,
                workExperience=defaultExp,
                education=defaultEdu,
                companyPeople=defaultSize,
                totalTag=defaultTag
            )
            salary = round(predicted_salary)

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': {
                    'predicted_salary': salary,
                    'params': {
                        'title': defaultTitle,
                        'city': defaultCity,
                        'workExperience': defaultExp,
                        'education': defaultEdu,
                        'companySize': defaultSize,
                        'tag': defaultTag
                    }
                }
            })
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '请求方法不支持'}, status=405)

# ======================== 模型页面 ========================
def model_chart_api(request):
    """模型页面数据API"""
    if request.method == 'GET':
        try:
            # 统一Token验证
            token = request.headers.get('Authorization')
            if not token:
                return JsonResponse({'error': '请先登录'}, status=401)

            now = timezone.now()
            try:
                user = User.objects.get(token=token)
                if not user.token_expire_time or user.token_expire_time <= now:
                    user.token = None
                    user.token_expire_time = None
                    user.save()
                    return JsonResponse({'error': '登录已过期，请重新登录'}, status=401)
            except User.DoesNotExist:
                return JsonResponse({'error': '请先登录'}, status=401)

            return JsonResponse({
                'success': True,
                'userInfo': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'data': {}
            })
        except Exception as e:
            return JsonResponse({'error': f'服务器错误: {str(e)}'}, status=500)

    return JsonResponse({'error': '只支持GET请求'}, status=405)