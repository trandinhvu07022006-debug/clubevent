import json
from unittest import TestCase
from unittest.mock import Mock

from .qa import access_log, application


class HealthBoundaryTests(TestCase):
    def setUp(self):
        self.web = Mock(return_value=[b"ready"])
        self.handle = application(self.web, {"commit": "a" * 40})
        self.response = Mock()

    def request(self, path, **extra):
        environ = {"PATH_INFO": path, "REQUEST_METHOD": "GET", "REMOTE_ADDR": "127.0.0.1",
                   "HTTP_HOST": "127.0.0.1:19835", **extra}
        return b"".join(self.handle(environ, self.response))

    def test_local_build_identity(self):
        self.assertEqual(json.loads(self.request("/health/version/"))["commit"], "a" * 40)
        self.assertIn(("Cache-Control", "no-store"), self.response.call_args.args[1])

    def test_diagnostics_are_private(self):
        for path in ("/health/version/", "/__kmg_version__/"):
            for headers in ({"REMOTE_ADDR": "192.0.2.1"}, {"HTTP_CF_RAY": "fixture"},
                            {"HTTP_X_FORWARDED_FOR": "192.0.2.1"}):
                with self.subTest(path=path, headers=headers):
                    self.assertNotIn(b"commit", self.request(path, **headers))
                    self.assertEqual(self.response.call_args.args[0], "404 Not Found")
        self.web.assert_not_called()

    def test_liveness_does_not_access_dependencies(self):
        self.assertEqual(self.request("/health/live/"), b'{"ok":true}')
        self.assertEqual(self.request("/health/live/", REQUEST_METHOD="HEAD"), b"")
        self.web.assert_not_called()

    def test_readiness_uses_existing_probe(self):
        self.assertEqual(self.request("/health/ready/"), b"ready")
        self.assertEqual(self.web.call_args.args[0]["PATH_INFO"], "/health/")

    def test_rejects_write_to_diagnostics_and_foreign_host(self):
        self.request("/health/version/", REQUEST_METHOD="POST")
        self.assertEqual(self.response.call_args.args[0], "405 Method Not Allowed")
        self.request("/", HTTP_HOST="other.invalid")
        self.assertEqual(self.response.call_args.args[0], "400 Bad Request")
        self.web.assert_not_called()

    def test_correlation_id_never_records_input(self):
        logger = Mock()
        self.handle = access_log(self.handle, "a" * 40, logger)
        self.request("/health/live/", HTTP_X_REQUEST_ID="caller", QUERY_STRING="not-logged",
                     HTTP_COOKIE="private")
        record = json.loads(logger.log.call_args.args[1])
        self.assertEqual(record["status"], 200)
        self.assertEqual(dict(self.response.call_args.args[1])["X-Request-ID"], record["request_id"])
        for value in ("caller", "private", "not-logged"):
            self.assertNotIn(value, str(record))
