import json
import subprocess
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from ipman.web.server import Handler


class CLITests(unittest.TestCase):
    def test_shortcut(self):
        out = subprocess.check_output([sys.executable,"-m","ipman","192.0.2.3/24","--json"])
        self.assertEqual(json.loads(out)["network"], "192.0.2.0")

    def test_bad_input(self):
        r = subprocess.run([sys.executable,"-m","ipman","subnet","wrong"], capture_output=True)
        self.assertEqual(r.returncode, 2)
        self.assertNotIn(b"Traceback", r.stderr)


class WebTests(unittest.TestCase):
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
        cls.thread.join()

    def post(self, operation, args):
        return json.load(urlopen(Request(self.base+"/api/"+operation, data=json.dumps(args).encode(),
                                        headers={"Content-Type":"application/json"}),timeout=5))

    def test_static(self):
        for path, snippet in [("/", b"IPMan"), ("/style.css", b":root"), ("/app.js", b"configurations")]:
            with urlopen(self.base+path, timeout=5) as r:
                self.assertIn(snippet, r.read())

    def test_operations(self):
        cases = [
            ("subnet", {"value":"2001:db8::/64"}, "usable_hosts", str(2**64-1)),
            ("convert", {"value":"0xC0A80101"}, "ip", "192.168.1.1"),
            ("contains", {"cidr":"10.0.0.0/8","value":"10.1.2.3"}, "contains", True),
            ("overlap", {"first":"10.0.0.0/8","second":"10.1.0.0/16"}, "overlap", True),
            ("hosts", {"value":"192.0.2.0/24","limit":2}, "addresses", ["192.0.2.1","192.0.2.2"]),
            ("split", {"cidr":"192.0.2.0/24","prefix":25}, "total", 2),
            ("range", {"first":"192.0.2.0","last":"192.0.2.255"}, "subnets", ["192.0.2.0/24"]),
            ("aggregate", {"values":["192.0.2.0/25","192.0.2.128/25"]}, "subnets", ["192.0.2.0/24"]),
            ("classify", {"value":"100.64.0.1"}, "cgnat_shared", True),
        ]
        for op, args, key, expected in cases:
            with self.subTest(op=op):
                self.assertEqual(self.post(op,args)[key], expected)

    def test_bad_request(self):
        with self.assertRaises(HTTPError) as e:
            self.post("subnet", {"value":"not an IP"})
        self.assertEqual(e.exception.code, 400)
        with self.assertRaises(HTTPError) as e:
            urlopen(Request(self.base,headers={"Host":"external.test"}),timeout=5)
        self.assertEqual(e.exception.code, 403)
