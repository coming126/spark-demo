from django.urls import path,include
from myApp import views

app_name = 'myApp'

urlpatterns = [
    path('index/', views.index,name="index"),
    path("login/", views.login,name="login"),
    path("registry/", views.registry,name="registry"),
    path("salaryChar/", views.salaryChar,name="salaryChar"),
    path("forgot/", views.forgot,name="forgot"),
    path('logout/',views.logout,name='logout'),
    path('educationChar/',views.educationChar,name='educationChar'),
    path('industryChar/',views.industryChar,name='industryChar'),
    path('cityChar/',views.cityChar,name='cityChar'),
    path('userData/',views.userData,name='userData'),
    path('changePassword/',views.changePassword,name='changePassword'),
    path('tableData/',views.tableData,name='tableData'),
    path('collectData/',views.collectData,name='collectData'),
    path('addHistory/<int:jobId>/',views.addHistory,name='addHistory'),
    path('delHistory/<int:jobId>/',views.delHistory,name='delHistory'),
    path('recommendPage/',views.recommendPage,name='recommendPage'),
    path('wordCloud/',views.wordCloud,name='wordCloud'),
    path('popularChar/',views.popularChar,name='popularChar'),
    path('predict/',views.predict,name='predict'),
    path('modelChar/',views.modelChar,name='modelChar'),

    path('api/', include('myApp.api.urls')),
]