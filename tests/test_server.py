import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from patchsentinel.server import Handler


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_health_endpoint(self):
        with urlopen(self.base + "/healthz") as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(json.loads(response.read())["status"], "ok")

    def test_analyze_endpoint(self):
        body = json.dumps({"log": "error[E0432]: unresolved import `crate::store`"}).encode()
        request = Request(self.base + "/api/analyze", data=body, headers={"Content-Type": "application/json"})
        with urlopen(request) as response:
            result = json.loads(response.read())
        self.assertEqual(result["category"], "rust.compile")
        self.assertEqual(result["confidence"], "high")
        self.assertTrue(result["futureagi"]["available"])
        self.assertTrue(all(check["passed"] for check in result["futureagi"]["checks"].values()))

    def test_empty_log_is_rejected(self):
        body = json.dumps({"log": " "}).encode()
        request = Request(self.base + "/api/analyze", data=body, headers={"Content-Type": "application/json"})
        with self.assertRaises(HTTPError):
            urlopen(request)


if __name__ == "__main__":
    unittest.main()
