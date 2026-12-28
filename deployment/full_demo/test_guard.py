from unittest.mock import Mock, patch

from django.test import RequestFactory, SimpleTestCase, override_settings

from .middleware import RESTRICTED, guard


@override_settings(ALLOWED_HOSTS=["testserver"])
class RestrictedPageTests(SimpleTestCase):
    def test_denial_renders_before_authentication_middleware(self):
        downstream = Mock()
        with patch("deployment.full_demo.middleware.private", return_value={}):
            handle = guard(downstream)
        for path in RESTRICTED:
            with self.subTest(path=path):
                response = handle(RequestFactory().get(path))
                self.assertContains(response, '<a href="/">', status_code=403)
                self.assertEqual(response["Cache-Control"], "private, no-store")
        downstream.assert_not_called()
