# myApp/api/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # 认证相关
    path('login/', views.login_api, name='api_login'),
    path('register/', views.register_api, name='api_register'),
    path('logout/', views.logout_api, name='api_logout'),
    path('forgot/', views.forgot_api, name='api_forgot'),
    path('change-password/', views.change_password_api, name='api_change_pwd'),
    path('check-auth/', views.check_auth_api, name='api_check_auth'),

    # 图表/数据相关
    path('index/', views.index_api, name='api_index'),
    path('education-chart/', views.education_chart_api, name='api_education_chart'),
    path('salary-chart/', views.salary_chart_api, name='api_salary_chart'),
    path('industry-chart/', views.industry_chart_api, name='api_industry_chart'),
    path('city-chart/', views.city_chart_api, name='api_city_chart'),
    path('popular-chart/', views.popular_chart_api, name='api_popular_chart'),

    # 职位/收藏相关
    path('table-data/', views.table_data_api, name='api_table_data'),
    path('add-history/', views.add_history_api, name='api_add_history'),
    path('collect-data/', views.collect_data_api, name='api_collect_data'),
    path('del-history/', views.del_history_api, name='api_del_history'),
    path('record-interest/', views.record_interest_api, name='api_record_interest'),
    path('user-interest/', views.user_interest_api, name='api_user_interest'),

    # 个人中心/推荐/预测
    path('user-data/', views.user_data_api, name='api_user_data'),
    path('word-cloud/', views.word_cloud_api, name='api_word_cloud'),
    path('recommend/', views.recommend_page_api, name='api_recommend'),
    path('predict/', views.predict_api, name='api_predict'),
    path('model-chart/', views.model_chart_api, name='api_model_chart'),
]