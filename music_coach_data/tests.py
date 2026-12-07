"""Run under the actual KMG settings, including MySQL. Not run in the packaging environment."""
from django.test import TestCase
from django.core.management import call_command
from django.core.management.base import CommandError
from django.contrib.auth import get_user_model
from django.db import IntegrityError,transaction
from io import StringIO
from . import models as m

class CatalogDBTests(TestCase):
    def seed(self):call_command('seed_music_coach',apply=True,stdout=StringIO())
    def test_dry_run(self):
        call_command('seed_music_coach',stdout=StringIO())
        self.assertEqual(m.Chord.objects.count(),0)
    def test_idempotent(self):
        self.seed();self.seed()
        self.assertEqual(m.Chord.objects.count(),30)
        self.assertEqual(m.Voicing.objects.count(),60)
        self.assertEqual(m.FingerPosition.objects.count(),360)
        self.assertEqual(m.PracticeSession.objects.count(),0)
        self.assertEqual(m.DatasetSample.objects.count(),0)
    def test_preserve_review(self):
        self.seed();v=m.Voicing.objects.first();v.status='approved';v.save(update_fields=['status']);self.seed();v.refresh_from_db();self.assertEqual(v.status,'approved')
    def test_conflicting_structure(self):
        self.seed();v=m.Voicing.objects.first();v.frets=[0]*6;v.save(update_fields=['frets'])
        with self.assertRaises(CommandError):self.seed()
    def test_unique_positions(self):
        self.seed();p=m.FingerPosition.objects.first()
        with self.assertRaises(IntegrityError),transaction.atomic():m.FingerPosition.objects.create(voicing=p.voicing,string=p.string,fret=0)
    def test_no_raw_media_or_user_seed(self):
        self.seed();self.assertFalse(m.DatasetSample.objects.exists());self.assertFalse(m.LearningProfile.objects.exists());self.assertFalse(m.AnalysisResult.objects.exists())

class PracticeServiceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_music_coach',apply=True,stdout=StringIO())
        cls.user=get_user_model().objects.create_user(username='coach-test-one')
        cls.other=get_user_model().objects.create_user(username='coach-test-two')
    def result(self):
        return {'schema_version':1,'engine_version':'0.1.0','target_chord':'C','status':'position_match',
                'contact_verified':False,'audio_status':'not_analyzed','candidates':[{'string':2,'fret':1,'x':0.4,'y':0.5}],
                'missing':[],'extra':[],'image':'must-not-persist'}
    def test_consent_required(self):
        from .services import begin_session
        with self.assertRaises(PermissionError):begin_session(user=self.user,client_key='s1')
    def test_owner_and_idempotence(self):
        from .services import begin_session,save_position_result
        session=begin_session(user=self.user,client_key='s1',consent=True)
        args=dict(user=self.user,session_id=session.pk,client_key='r1',result=self.result(),consent=True)
        saved=save_position_result(**args);self.assertEqual(save_position_result(**args).pk,saved.pk)
        self.assertEqual(saved.evidence['candidates'],[{'string':2,'fret':1}]);self.assertNotIn('image',saved.evidence)
        args['user']=self.other
        with self.assertRaises(m.PracticeSession.DoesNotExist):save_position_result(**args)
    def test_reject_audio_claim(self):
        from .services import begin_session,save_position_result
        session=begin_session(user=self.user,client_key='s1',consent=True);r=self.result();r['contact_verified']=True
        with self.assertRaises(ValueError):save_position_result(user=self.user,session_id=session.pk,client_key='r1',result=r,consent=True)
    def test_delete_only_owner(self):
        from .services import begin_session,delete_practice_history
        begin_session(user=self.user,client_key='s1',consent=True);begin_session(user=self.other,client_key='s1',consent=True)
        delete_practice_history(user=self.user)
        self.assertFalse(m.PracticeSession.objects.filter(user=self.user).exists());self.assertTrue(m.PracticeSession.objects.filter(user=self.other).exists())

class BaselineReadinessTests(TestCase):
    def test_check_seeded_baseline(self):
        call_command('seed_music_coach',apply=True,stdout=StringIO())
        call_command('check_music_coach',stdout=StringIO())
    def test_missing_catalog(self):
        with self.assertRaises(CommandError):
            call_command('check_music_coach',stdout=StringIO())
    def test_missing_voicing(self):
        call_command('seed_music_coach',apply=True,stdout=StringIO())
        m.Voicing.objects.filter(chord__symbol='C',code='baseline-open').delete()
        with self.assertRaises(CommandError):
            call_command('check_music_coach',stdout=StringIO())
