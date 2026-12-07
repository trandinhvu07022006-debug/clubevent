"""Run inside the real Django checkout: manage.py test aiassist.music_coach.
Detector is mocked; real CV must be validated separately.
"""
import base64
import io
import json
from types import SimpleNamespace
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.http import Http404
from django.test import Client, RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from PIL import Image
from .views import MAX_BODY, analyze
from .detector import MAX_BYTES, DetectorUnavailable

@override_settings(MUSIC_COACH_ENABLED=True)
class EndpointTests(SimpleTestCase):
    def payload(self):
        img=io.BytesIO();Image.new('RGB',(100,100)).save(img,format='JPEG')
        return {'chord':'C','corners':[[.1,.1],[.1,.8],[.9,.8],[.9,.1]],'image':base64.b64encode(img.getvalue()).decode()}
    def request(self,payload,authenticated=True,csrf=True):
        r=RequestFactory().post('/troly/music-coach/phan-tich/',data=json.dumps(payload),content_type='application/json')
        r.user=SimpleNamespace(is_authenticated=authenticated)
        r._dont_enforce_csrf_checks=csrf
        return r
    @patch('aiassist.music_coach.views.is_rate_limited',return_value=False)
    def test_no_hand(self,limit):
        with patch('aiassist.music_coach.views.detect',return_value=[]):
            resp=analyze(self.request(self.payload()));self.assertEqual(resp.status_code,200);self.assertEqual(json.loads(resp.content)['status'],'insufficient_evidence')
    @patch('aiassist.music_coach.views.is_rate_limited',return_value=False)
    def test_missing_detector(self,limit):
        with patch('aiassist.music_coach.views.detect',side_effect=DetectorUnavailable()):self.assertEqual(analyze(self.request(self.payload())).status_code,503)
    @patch('aiassist.music_coach.views.is_rate_limited',return_value=False)
    def test_invalid(self,limit):
        p=self.payload();p['corners']=[];self.assertEqual(analyze(self.request(p)).status_code,400)
    @patch('aiassist.music_coach.views.is_rate_limited', return_value=False)
    def test_invalid_coordinate_is_rejected(self, limit):
        values = (10**400, -(10**400), float('nan'), float('inf'), float('-inf'), True, False, -0.01, 1.01)
        for value in values:
            with self.subTest(value=value):
                payload = self.payload()
                payload['corners'][0][0] = value
                self.assertEqual(analyze(self.request(payload)).status_code, 400)

    def test_auth(self):self.assertEqual(analyze(self.request(self.payload(),authenticated=False)).status_code,401)
    def test_csrf(self):self.assertEqual(analyze(self.request(self.payload(),csrf=False)).status_code,403)
    @override_settings(MUSIC_COACH_ENABLED=False)
    def test_disabled(self):
        with self.assertRaises(Http404):analyze(self.request(self.payload()))
    @patch('aiassist.music_coach.views.is_rate_limited',return_value=True)
    def test_limit(self,limit):self.assertEqual(analyze(self.request(self.payload())).status_code,429)


class CoachNavigationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username="coach-navigation")

    @override_settings(MUSIC_COACH_ENABLED=False)
    def test_disabled_hides_chat_link_and_blocks_coach_page(self):
        self.client.force_login(self.user)
        coach_url = reverse("aiassist:music_coach")
        self.assertNotContains(self.client.get(reverse("aiassist:chat")), coach_url)
        self.assertEqual(self.client.get(coach_url).status_code, 404)

    @override_settings(MUSIC_COACH_ENABLED=True)
    def test_signed_in_user_can_open_coach_from_chat(self):
        self.client.force_login(self.user)
        coach_url = reverse("aiassist:music_coach")
        self.assertEqual(coach_url, "/troly/music-coach/")
        self.assertContains(self.client.get(reverse("aiassist:chat")), coach_url)
        page = self.client.get(coach_url)
        self.assertContains(page, reverse("aiassist:music_coach_analyze"))
        self.assertContains(page, "js/music_coach.js")

    @override_settings(MUSIC_COACH_ENABLED=True)
    def test_guest_cannot_open_coach_page(self):
        coach_url = reverse("aiassist:music_coach")
        login_url = reverse("accounts:login")
        self.assertNotContains(self.client.get(reverse("aiassist:chat")), coach_url)
        self.assertRedirects(
            self.client.get(coach_url),
            f"{login_url}?next={coach_url}",
            fetch_redirect_response=False,
        )


@override_settings(MUSIC_COACH_ENABLED=True)
class CoachHttpTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username='coach-http')

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.user)
        page = self.client.get(reverse('aiassist:music_coach'))
        self.assertEqual(page.status_code, 200)
        self.csrf_token = self.client.cookies['csrftoken'].value
        self.endpoint = reverse('aiassist:music_coach_analyze')

    @staticmethod
    def payload(size=(100, 100), image_data=None):
        if image_data is None:
            buffer = io.BytesIO()
            Image.new('RGB', size).save(buffer, format='JPEG')
            image_data = buffer.getvalue()
        return {
            'chord': 'C',
            'corners': [[.1, .1], [.1, .8], [.9, .8], [.9, .1]],
            'image': base64.b64encode(image_data).decode('ascii'),
        }

    def post(self, payload, ip, *, csrf=True):
        headers = {'HTTP_X_CSRFTOKEN': self.csrf_token} if csrf else {}
        return self.client.post(
            self.endpoint, data=payload, content_type='application/json', REMOTE_ADDR=ip, **headers,
        )

    @patch('aiassist.music_coach.views.detect', return_value=[])
    def test_authentication_csrf_and_feature_flag(self, detect):
        payload = self.payload()
        ip = '192.0.2.20'
        self.assertEqual(self.post(payload, ip, csrf=False).status_code, 403)
        with override_settings(MUSIC_COACH_ENABLED=False):
            self.assertEqual(self.post(payload, ip).status_code, 404)
        self.client.logout()
        self.client.cookies['csrftoken'] = self.csrf_token
        self.assertEqual(self.post(payload, ip).status_code, 401)
        detect.assert_not_called()

    @patch('aiassist.music_coach.views.detect', return_value=[])
    def test_rate_limit_blocks_seventh_request_and_preserves_other_ips(self, detect):
        payload = self.payload()
        for _ in range(6):
            self.assertEqual(self.post(payload, '192.0.2.21').status_code, 200)
        self.assertEqual(self.post(payload, '192.0.2.21').status_code, 429)
        self.assertEqual(self.post(payload, '192.0.2.22').status_code, 200)
        self.assertEqual(detect.call_count, 7)

    @patch('aiassist.music_coach.views.detect', return_value=[])
    def test_rejects_body_bytes_pixels_and_small_image_before_detection(self, detect):
        ip = '192.0.2.23'
        oversized_body = json.dumps({'image': 'a' * MAX_BODY})
        self.assertEqual(self.post(oversized_body, ip).status_code, 413)
        cases = (
            self.payload(image_data=b'a' * (MAX_BYTES + 1)),
            self.payload(size=(2000, 1001)),
            self.payload(size=(63, 100)),
        )
        for payload in cases:
            self.assertEqual(self.post(payload, ip).status_code, 400)
        detect.assert_not_called()
        self.assertEqual(self.post(self.payload(), ip).status_code, 200)
        detect.assert_called_once()
