import importlib.util
from pathlib import Path
import unittest
import sys
script = Path(__file__).resolve().parents[1] / "skills/gateway-failure-lab/scripts/gateway_lab.py"
class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(script.is_file(),"gateway lab implementation missing")
        spec = importlib.util.spec_from_file_location("gateway_lab", script)
        self.m = importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=self.m
        spec.loader.exec_module(self.m)
    def test_known_success_and_uncertain_halt(self):
        self.assertEqual(self.m.evaluate("success",0,"fixture answer","",[1,0],0.2,[]),[])
        self.assertEqual(self.m.evaluate("malformed",1,"","uncertain outcome",[1,0],0.2,[]),[])
    def test_positive_backup_and_retry_controls(self):
        self.assertEqual(self.m.evaluate("fallback-control",0,"fixture answer","",[1,1],0.2,[]),[])
        self.assertEqual(self.m.evaluate("retry-control",0,"fixture answer","",[2,0],0.2,[]),[])
        self.assertTrue(self.m.evaluate("fallback-control",0,"fixture answer","",[1,0],0.2,[]))
    def test_uncertain_replay_even_when_exit_is_failure(self):
        self.assertTrue(self.m.evaluate("malformed",1,"","uncertain outcome",[1,1],0.2,[]))
        self.assertTrue(self.m.evaluate("malformed",1,"","uncertain outcome",[2,0],0.2,[]))
    def test_wrong_class_or_missing_observation(self):
        self.assertTrue(self.m.evaluate("malformed",1,"","generic failure",[1,0],0.2,[]))
        self.assertTrue(self.m.evaluate("malformed",1,"","uncertain outcome",[0,0],0.2,[]))
    def test_failure_must_not_be_reported_as_success(self):
        self.assertTrue(self.m.evaluate("refusal",0,"fixture answer","stopped on refusal or content filter",[1,0],0.2,[]))
    def test_deadline_bound_and_protocol_errors(self):
        self.assertTrue(self.m.evaluate("slow",1,"","uncertain outcome",[1,0],3.5,[]))
        self.assertTrue(self.m.evaluate("success",0,"fixture answer","",[1,0],0.2,["bad request"]))
    def test_redacted_diagnostics_and_unknown_case(self):
        self.assertTrue(self.m.evaluate("malformed",1,"","uncertain outcome synthetic-secret-prompt",[1,0],0.2,[]))
        with self.assertRaises(ValueError):
            self.m.evaluate("unrecognized",0,"","",[0,0],0,[])
if __name__=="__main__":
    unittest.main()
