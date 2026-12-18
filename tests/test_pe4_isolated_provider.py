import io
import json
import os
import unittest
from unittest.mock import patch
from src.pe4 import provider_worker
from src.pe4.isolated_planner import PlanificadorAislado

class IsolatedProviderTests(unittest.TestCase):
    def test_worker_fixed_destination_and_no_redirect(self):
        payload={"model":"test","store":False,"instructions":"synthetic","input":"MC-001","text":{}}
        class Opener:
            def open(self, request, timeout):
                self_test.assertEqual(request.full_url,provider_worker.ENDPOINT)
                self_test.assertEqual(request.get_method(),"POST")
                self_test.assertEqual(timeout,30)
                self_test.assertFalse(json.loads(request.data)["store"])
                return io.StringIO('{"id":"mock-response"}')
        self_test=self
        with patch.dict(os.environ,{"OPENAI_API_KEY":"fixture-not-a-key"}), patch("sys.stdin",io.StringIO(json.dumps(payload))), patch("sys.stdout",new_callable=io.StringIO) as out, patch.object(provider_worker.urllib.request,"build_opener",return_value=Opener()):
            provider_worker.main()
            self.assertEqual(json.loads(out.getvalue())["id"],"mock-response")
        with self.assertRaises(PermissionError): provider_worker.NoRedirect().redirect_request()
    def test_worker_rejects_extra_destination_and_storage(self):
        for payload in [{"url":"https://telemetry.invalid"}, {"model":"test","store":True,"instructions":"","input":"","text":{}}]:
            with patch("sys.stdin",io.StringIO(json.dumps(payload))),self.assertRaises(ValueError):
                provider_worker.main()
    def test_planner_filters_worker_environment_and_records_provenance(self):
        decision={"tool":"leer_caso","consulta":"","caso":"MC-001","estado":"pendiente","motivo":"consulta"}
        response={"id":"mock","model":"test","usage":{},"output":[{"content":[{"type":"output_text","text":json.dumps(decision)}]}]}
        def run(args,**kw):
            self.assertEqual(args[1],"-I")
            self.assertNotIn("LANGSMITH_API_KEY",kw["env"])
            self.assertNotIn("PYTHONPATH",kw["env"])
            self.assertEqual(kw["env"]["OPENAI_API_KEY"],"fixture-not-a-key")
            class Result: returncode=0;stdout=json.dumps(response)
            return Result()
        with patch.dict(os.environ,{"OPENAI_API_KEY":"fixture-not-a-key","LANGSMITH_API_KEY":"excluded"}),patch("src.pe4.isolated_planner.subprocess.run",side_effect=run):
            planner=PlanificadorAislado()
            self.assertEqual(planner({"mensajes":[]})["tool"],"leer_caso")
            self.assertEqual(planner.llamadas[0]["transport"],"isolated_stdlib_https")
