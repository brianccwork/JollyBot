import io
import json
from pathlib import Path
import unittest
from urllib.error import HTTPError
from check_discloud import check_backend, check_package, ROOT

class PreflightTests(unittest.TestCase):
    def test_packaged_source_has_the_runtime_files_and_dependencies(self):
        self.assertEqual(check_package(ROOT), [])

    def test_old_backend_is_rejected_without_a_signed_post(self):
        calls = []
        def opener(request, **kwargs):
            calls.append(request)
            if request.full_url.endswith("/health"):
                return io.BytesIO(json.dumps({"configured": True, "version": "3.2.0"}).encode())
            raise HTTPError(request.full_url, 404, "Not Found", {}, None)
        errors = check_backend("https://jolly.example", opener)
        self.assertTrue(any("3.2.0" in e for e in errors))
        self.assertTrue(any("404" in e for e in errors))
        self.assertEqual({r.get_method() for r in calls}, {"GET"})

    def test_matching_public_backend_passes_the_read_only_check(self):
        def opener(request, **kwargs):
            if request.full_url.endswith("/health"):
                return io.BytesIO(json.dumps({"configured": True, "version": "3.3.1", "visibility": "public", "word_count": 100}).encode())
            raise HTTPError(request.full_url, 405, "Method Not Allowed", {}, None)
        self.assertEqual(check_backend("https://jolly.example", opener), [])

if __name__ == "__main__":
    unittest.main()
