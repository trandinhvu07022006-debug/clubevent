from django.urls import path
from config.urls import urlpatterns as original
from . import views

urlpatterns = [path("demo/", views.index), path("demo/status/", views.status), path("demo/knowledge/", views.knowledge), *original]
