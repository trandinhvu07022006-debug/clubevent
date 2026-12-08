from django.conf import settings
from django.db import models

class Instrument(models.Model):
    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=120)
    string_count = models.PositiveIntegerField(default=6)
    tuning = models.JSONField(default=list, blank=True)
    enabled = models.BooleanField(default=False)
    class Meta:
        db_table = 'music_instrument'

class Chord(models.Model):
    instrument = models.ForeignKey('Instrument', on_delete=models.PROTECT)
    symbol = models.CharField(max_length=24)
    name = models.CharField(max_length=120)
    root_pc = models.PositiveIntegerField(default=0)
    intervals = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=16, default='draft')
    class Meta:
        db_table = 'music_chord'
        constraints = [models.UniqueConstraint(fields=['instrument', 'symbol'], name='mc_chord_symbol_uq')]

class Voicing(models.Model):
    chord = models.ForeignKey('Chord', on_delete=models.PROTECT)
    code = models.CharField(max_length=48)
    frets = models.JSONField(default=list, blank=True)
    source = models.CharField(max_length=160)
    status = models.CharField(max_length=16, default='draft')
    notes = models.TextField(blank=True)
    class Meta:
        db_table = 'music_voicing'
        constraints = [models.UniqueConstraint(fields=['chord', 'code'], name='mc_voicing_code_uq')]

class FingerPosition(models.Model):
    voicing = models.ForeignKey('Voicing', on_delete=models.CASCADE)
    string = models.PositiveIntegerField(default=0)
    fret = models.SmallIntegerField()
    finger = models.PositiveSmallIntegerField(null=True, blank=True)
    class Meta:
        db_table = 'music_finger_position'
        constraints = [models.UniqueConstraint(fields=['voicing', 'string'], name='mc_position_string_uq'), models.CheckConstraint(condition=models.Q(string__gte=1, string__lte=6, fret__gte=-1, fret__lte=24), name='mc_position_range_ck'), models.CheckConstraint(condition=models.Q(finger__isnull=True) | models.Q(finger__gte=1, finger__lte=4), name='mc_finger_range_ck')]

class ErrorType(models.Model):
    code = models.CharField(max_length=48, unique=True)
    name = models.CharField(max_length=120)
    modality = models.CharField(max_length=24)
    guidance = models.TextField(blank=True)
    status = models.CharField(max_length=16, default='draft')
    class Meta:
        db_table = 'music_error_type'

class Exercise(models.Model):
    code = models.CharField(max_length=48, unique=True)
    instrument = models.ForeignKey('Instrument', on_delete=models.PROTECT)
    title = models.CharField(max_length=160)
    level = models.PositiveIntegerField(default=1)
    kind = models.CharField(max_length=32)
    targets = models.JSONField(default=list, blank=True)
    instructions = models.TextField(blank=True)
    status = models.CharField(max_length=16, default='draft')
    class Meta:
        db_table = 'music_exercise'

class MetricDefinition(models.Model):
    code = models.CharField(max_length=48, unique=True)
    name = models.CharField(max_length=120)
    unit = models.CharField(max_length=32)
    definition = models.TextField(blank=True)
    class Meta:
        db_table = 'music_metric_definition'

class ModelVersion(models.Model):
    code = models.CharField(max_length=64)
    version = models.CharField(max_length=40)
    modality = models.CharField(max_length=24)
    artifact_ref = models.CharField(max_length=255, blank=True)
    sha256 = models.CharField(max_length=64, blank=True)
    config = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=16, default='planned')
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = 'music_model_version'
        constraints = [models.UniqueConstraint(fields=['code', 'version'], name='mc_model_version_uq')]

class Dataset(models.Model):
    code = models.CharField(max_length=64)
    version = models.CharField(max_length=40)
    title = models.CharField(max_length=180)
    source_url = models.URLField(max_length=500, blank=True)
    modality = models.CharField(max_length=32)
    license_note = models.TextField(blank=True)
    status = models.CharField(max_length=24, default='reference_only')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="research_datasets")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="assigned_research_datasets")
    research_config = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = 'music_dataset'
        constraints = [models.UniqueConstraint(fields=['code', 'version'], name='mc_dataset_version_uq')]

class DatasetSubject(models.Model):
    dataset = models.ForeignKey('Dataset', on_delete=models.CASCADE)
    subject_code = models.CharField(max_length=64)
    split = models.CharField(max_length=16)
    consent_ref = models.CharField(max_length=160, blank=True)
    consent_status = models.CharField(max_length=16, default='pending')
    class Meta:
        db_table = 'music_dataset_subject'
        constraints = [models.UniqueConstraint(fields=['dataset', 'subject_code'], name='mc_subject_code_uq')]

class DatasetSample(models.Model):
    subject = models.ForeignKey('DatasetSubject', on_delete=models.CASCADE)
    sample_key = models.CharField(max_length=96)
    media_ref = models.CharField(max_length=255)
    sha256 = models.CharField(max_length=64, blank=True)
    annotation = models.JSONField(default=dict, blank=True)
    review_status = models.CharField(max_length=16, default='draft')
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = 'music_dataset_sample'
        constraints = [models.UniqueConstraint(fields=['subject', 'sample_key'], name='mc_sample_key_uq')]

class LearningProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="music_coach_learning_profile")
    level = models.PositiveIntegerField(default=1)
    preferences = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        db_table = 'music_learning_profile'

class PracticeSession(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='music_practice_sessions')
    exercise = models.ForeignKey('Exercise', on_delete=models.PROTECT, null=True, blank=True)
    instrument = models.ForeignKey('Instrument', on_delete=models.PROTECT)
    client_key = models.CharField(max_length=64)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = 'music_practice_session'
        constraints = [models.UniqueConstraint(fields=['user', 'client_key'], name='mc_session_client_uq')]
        indexes = [models.Index(fields=['user', 'started_at'], name='mc_session_user_time_ix')]

class AnalysisResult(models.Model):
    session = models.ForeignKey('PracticeSession', on_delete=models.CASCADE)
    model_version = models.ForeignKey('ModelVersion', on_delete=models.PROTECT)
    target_chord = models.ForeignKey('Chord', on_delete=models.PROTECT)
    client_key = models.CharField(max_length=64)
    status = models.CharField(max_length=32)
    schema_version = models.PositiveIntegerField(default=1)
    evidence = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = 'music_analysis_result'
        constraints = [models.UniqueConstraint(fields=['session', 'client_key'], name='mc_result_client_uq')]
        indexes = [models.Index(fields=['session', 'created_at'], name='mc_result_time_ix')]

class AnalysisError(models.Model):
    result = models.ForeignKey('AnalysisResult', on_delete=models.CASCADE)
    error_type = models.ForeignKey('ErrorType', on_delete=models.PROTECT)
    detail = models.JSONField(default=dict, blank=True)
    class Meta:
        db_table = 'music_analysis_error'
        constraints = [models.UniqueConstraint(fields=['result', 'error_type'], name='mc_result_error_uq')]

class EvaluationRun(models.Model):
    code = models.CharField(max_length=80, unique=True)
    model_version = models.ForeignKey('ModelVersion', on_delete=models.PROTECT)
    dataset = models.ForeignKey('Dataset', on_delete=models.PROTECT)
    split = models.CharField(max_length=16, default='test')
    protocol = models.JSONField(default=dict, blank=True)
    metrics = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=16, default='planned')
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = 'music_evaluation_run'
