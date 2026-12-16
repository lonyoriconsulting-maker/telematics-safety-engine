from django.contrib import admin
from django.urls import path, include
from engine.views import operator_dashboard

urlpatterns = [
    path('', operator_dashboard, name='operator-dashboard'),
    path('admin/', admin.site.urls),
    path('api/', include('engine.urls')),
]
