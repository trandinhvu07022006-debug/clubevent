from django.urls import path
from . import views

urlpatterns = [
    path('', views.coach_page, name='music_coach'),
    path('phan-tich/', views.analyze, name='music_coach_analyze'),
]
