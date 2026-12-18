import socket
import unittest
import httpx2
from src.pe4.egress import install,restore,ProviderClient

class EgressControls(unittest.TestCase):
    def tearDown(self): restore()
    def test_external_socket_blocked_before_dns(self):
        install()
        with socket.socket() as sock:
            with self.assertRaises(PermissionError): sock.connect(("telemetry.invalid",443))
    def test_http_destination_allowlist(self):
        install()
        def mock(request): return httpx2.Response(200,json={"ok":True},request=request)
        with ProviderClient(transport=httpx2.MockTransport(mock)) as client:
            with self.assertRaises(PermissionError):
                client.send(httpx2.Request("POST","https://telemetry.invalid/v1/events"))
            response=client.send(httpx2.Request("POST","https://api.openai.com/v1/responses",json={}))
            self.assertEqual(response.status_code,200)
