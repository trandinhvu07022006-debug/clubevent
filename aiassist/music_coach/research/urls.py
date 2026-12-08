from django.urls import path

from . import demo, studio, synthetic_demo

urlpatterns = [
    path("demo/", demo.dashboard, name="research_demo"),
    path("demo/audio/", demo.audio, name="research_demo_audio"),
    path("demo/synthetic/", synthetic_demo.dashboard, name="research_synthetic"),
    path("demo/synthetic/<slug:group>/<slug:sample_id>/", synthetic_demo.asset, name="research_synthetic_asset"),
    path("demo/photo/<str:photo_id>/", demo.photo, name="research_demo_photo"),
    path("debug/", demo.debug, name="research_debug"),
    path("debug/analyze/", studio.debug_api, name="research_debug_api"),
    path("datasets/", studio.datasets, name="research_datasets"),
    path("datasets/<int:dataset_id>/", studio.dataset_detail, name="research_dataset"),
    path("datasets/<int:dataset_id>/export/<str:format>/", studio.dataset_export, name="research_export"),
    path("datasets/<int:dataset_id>/images/<int:sample_id>/", studio.annotation, name="research_annotation"),
    path("datasets/<int:dataset_id>/images/<int:sample_id>/file/", studio.photo, name="research_photo"),
    path("datasets/<int:dataset_id>/images/<int:sample_id>/suggest/", studio.suggest, name="research_suggest"),
    path("experiments/", studio.experiments, name="research_experiments"),
    path("experiments/<int:run_id>/<str:format>/", studio.run_export, name="research_run_export"),
]
