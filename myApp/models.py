from django.db import models

# Create your models here.
class User(models.Model):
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
    id=models.AutoField("id",primary_key=True)
    jobId = models.CharField("jobId",max_length=255,default='')
    user=models.ForeignKey(User,on_delete=models.CASCADE)
    count = models.IntegerField("收藏次数",default=1)

    class Meta:
        db_table = 'history'