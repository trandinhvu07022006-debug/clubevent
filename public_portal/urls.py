from django.urls import path

from . import views

app_name = "public_portal"

urlpatterns = [
    path("portal/", views.old_home, name="home"),
    path("lien-he/", views.contact, name="contact"),
    path("lien-he/hop-thu/", views.inbox, name="inbox"),
]
