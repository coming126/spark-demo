from django.db import models

# Create your models here.
class User(models.Model):
    """用户表"""
    id=models.AutoField("id",primary_key=True)
    username = models.CharField("username",max_length=255, unique=True)
    password = models.CharField("password",max_length=255)
    email = models.EmailField(unique=True)
    create_time = models.DateTimeField(auto_now_add=True)
    token = models.CharField(max_length=100, blank=True, null=True)
    token_expire_time = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'myApp_user'

class History(models.Model):
    """职位收藏表"""
    id=models.AutoField("id",primary_key=True)
    jobId = models.CharField("jobId",max_length=255,default='')
    user=models.ForeignKey(User,on_delete=models.CASCADE)
    count = models.IntegerField("收藏次数",default=1)

    class Meta:
        db_table = 'history'


class UserInterest(models.Model):
    """用户兴趣表 - 记录用户对职位的感兴趣程度"""

    user = models.ForeignKey('User', on_delete=models.CASCADE, db_column='user_id')
    job_id = models.CharField(max_length=50, verbose_name='职位ID')
    job_title = models.CharField(max_length=255, verbose_name='职位名称')
    company = models.CharField(max_length=255, verbose_name='公司名称', blank=True, null=True)
    city = models.CharField(max_length=100, verbose_name='城市', blank=True, null=True)

    # 核心指标
    view_count = models.IntegerField(default=1, verbose_name='浏览次数')
    total_duration = models.IntegerField(default=0, verbose_name='总停留时长(秒)')
    avg_duration = models.FloatField(default=0, verbose_name='平均停留时长(秒)')
    last_duration = models.IntegerField(default=0, verbose_name='最近停留时长(秒)')
    interest_score = models.IntegerField(default=0, verbose_name='兴趣评分(0-100)')

    # 时间
    first_view_time = models.DateTimeField(auto_now_add=True, verbose_name='首次查看')
    last_view_time = models.DateTimeField(auto_now=True, verbose_name='最近查看')

    class Meta:
        db_table = 'myApp_user_interest'
        unique_together = (('user', 'job_id'),)