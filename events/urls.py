from django.urls import path

from . import views

app_name = "events"

urlpatterns = [
    path("sukien/", views.event_list, name="list"),
    path("sukien/<int:pk>/", views.event_detail, name="detail"),
    path("sukien/tao/", views.event_create, name="create"),
    path("sukien/<int:pk>/sua/", views.event_update, name="update"),
    path("sukien/<int:pk>/truyenthong/", views.event_media_ai, name="media_ai"),
    path("sukien/<int:pk>/trangthai/", views.event_set_status, name="set_status"),
    path("sukien/<int:pk>/gui-duyet/", views.event_submit, name="submit"),
    path("sukien/<int:pk>/loaive/them/", views.ticket_type_create, name="tt_create"),
    path("sukien/<int:pk>/phancong/", views.event_staff, name="staff"),
    path("phancong/<int:pk>/thuhoi/", views.event_staff_remove, name="staff_remove"),
    path("loaive/<int:pk>/sua/", views.ticket_type_update, name="tt_update"),
    path("loaive/<int:pk>/xoa/", views.ticket_type_delete, name="tt_delete"),
    path("sukien/<int:pk>/lich.ics", views.event_ics_download, name="ics"),
    path("lich/", views.event_calendar, name="calendar"),
    path("chungnhan/<int:pk>/", views.certificate, name="certificate"),
    path("chungnhan/xacthuc/<str:code>/<str:token>/", views.certificate_verify,
         name="cert_verify"),
    path("thongke/", views.dashboard, name="dashboard"),
]
