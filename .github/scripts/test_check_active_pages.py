import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import check_active_pages as pages


class PagesDeploymentTest(unittest.TestCase):
    def probe(self, states, exit_code):
        log = io.StringIO()
        command = ["sh", "-c", f"echo probe-diagnostic; exit {exit_code}"]
        with patch.object(pages, "deployment_state", side_effect=states):
            with redirect_stdout(log):
                status = pages.check_deployment(command)
        return status, log.getvalue()

    def test_superseded_before_probes(self):
        status, output = self.probe(["INACTIVE"], 1)
        self.assertEqual(status, 0)
        self.assertIn("superseded", output)
        self.assertNotIn("probe-diagnostic", output)

    def test_deployment_replaced_during_failing_probe(self):
        status, output = self.probe(["ACTIVE", "INACTIVE"], 1)
        self.assertEqual(status, 0)
        self.assertIn("superseded", output)
        self.assertNotIn("probe-diagnostic", output)

    def test_current_failure_keeps_diagnostics(self):
        status, output = self.probe(["ACTIVE", "ACTIVE"], 1)
        self.assertEqual(status, 1)
        self.assertIn("probe-diagnostic", output)

    def test_current_success_keeps_output(self):
        status, output = self.probe(["ACTIVE"], 0)
        self.assertEqual(status, 0)
        self.assertIn("probe-diagnostic", output)

    def test_final_lookup_error_preserves_probe_failure(self):
        log = io.StringIO()
        with patch.object(pages, "deployment_state", side_effect=["ACTIVE", OSError("unavailable")]):
            with redirect_stdout(log), self.assertRaises(OSError):
                pages.check_deployment(["sh", "-c", "echo probe-diagnostic; exit 1"])
        self.assertIn("probe-diagnostic", log.getvalue())

    def test_finds_triggering_run_among_redeployments_of_one_commit(self):
        url = "https://github.com/my/repo/actions/runs/123"
        response = [{"data": {"repository": {"object": {"deployments": {"nodes": nodes}}}}}
                    for nodes in (
                        [{"state": "ACTIVE", "latestStatus": {"logUrl": url + "4/job/1"}}],
                        [{"state": "INACTIVE", "latestStatus": {"logUrl": url + "/job/2"}}],
                    )]
        context = {"GITHUB_REPOSITORY": "my/repo", "DEPLOYED_SHA": "a" * 40,
                   "PAGES_RUN_URL": url}
        with patch.dict(pages.os.environ, context):
            with patch.object(pages.subprocess, "check_output", return_value=json.dumps(response)):
                self.assertEqual(pages.deployment_state(), "INACTIVE")


if __name__ == "__main__":
    unittest.main()
