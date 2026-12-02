import json
from pathlib import Path
import subprocess
import sys
import unittest

class DeploymentManifestTests(unittest.TestCase):
    def test_each_workload_pins_the_recorded_digest_and_renders_consistently(self):
        root = Path(__file__).resolve().parents[1]
        revision = "a" * 40
        digest = "sha256:" + "b" * 64
        for component, kind in (("app", "Deployment"), ("plugin", "DaemonSet")):
            with self.subTest(component=component):
                command = [
                    sys.executable, str(root / "scripts" / "render_k8s.py"),
                    "--component", component, "--source-revision", revision, "--image-digest", digest,
                ]
                rendered = subprocess.check_output(command, text=True)
                self.assertEqual(rendered, subprocess.check_output(command, text=True))
                manifest = json.loads(rendered)
                workload = next(item for item in manifest["items"] if item["kind"] == kind)
                template = workload["spec"]["template"]
                for obj in (workload, template):
                    self.assertEqual(obj["metadata"]["annotations"]["speech.panghuer.top/image-digest"], digest)
                    self.assertEqual(obj["metadata"]["annotations"]["speech.panghuer.top/source-revision"], revision)
                for container in template["spec"]["containers"]:
                    self.assertTrue(container["image"].endswith(":latest@" + digest))
