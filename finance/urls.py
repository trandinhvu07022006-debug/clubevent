from django.urls import path

from . import dues_views, views

app_name = "finance"

urlpatterns = [
    path("tai-chinh/", views.finance_hub, name="hub"),
    path("tai-chinh/phieu/<int:pk>/", views.transaction_detail, name="transaction_detail"),
    path("tai-chinh/phieu/<int:pk>/chung-tu/", views.transaction_receipt, name="transaction_receipt"),
    path("tai-chinh/ky-quy/", dues_views.periods, name="periods"),
    path("tai-chinh/ky-quy/<int:pk>/", dues_views.period, name="period"),
    path("tai-chinh/ky-quy/<int:pk>/theo-doi.csv", dues_views.period_csv, name="period_csv"),
    path("tai-chinh/ky-quy/thanh-vien/<int:pk>/", dues_views.due, name="due"),
    path("tai-chinh/so-cai.csv", views.ledger_csv, name="ledger_csv"),
]
