from django.urls import path
from django.views.generic import RedirectView
from config.urls import urlpatterns as original

urlpatterns = [path("demo/", RedirectView.as_view(pattern_name="pages:home")), *original]
