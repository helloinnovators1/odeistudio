"""Regression tests for the offline ODEI readiness checker."""
import json
import subprocess
import sys
import unittest
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "scripts" / "odei_readiness.py"
PACKAGER = ROOT / "scripts" / "package_odei_web.py"


class ReadinessCheckerTests(unittest.TestCase):
    def run_checker(self, *args):
        return subprocess.run(
            [sys.executable, str(CHECKER), *args],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )

    def test_all_documented_deployment_profiles_are_assessable_offline(self):
        for provider in ("vercel", "namecheap-shared", "namecheap-dns", "bluehost-shared", "bluehost-cpanel", "namecheap-vps", "bluehost-vps", "bluehost-whm-vps", "docker-host", "kubernetes"):
            with self.subTest(provider=provider):
                result = self.run_checker("--provider", provider, "--json")
                self.assertEqual(result.returncode, 0, result.stderr)
                payload = json.loads(result.stdout)
                self.assertEqual(payload["readiness"], "configuration-ready-not-publishable")
                self.assertFalse(payload["account_connected"])
                self.assertEqual(payload["checks"][1]["status"], "not-connected")
                if provider.endswith("-vps") or provider == "bluehost-whm-vps":
                    self.assertIn(
                        {"gate": "host-plan-and-container-runtime", "status": "manual-host-validation-required"},
                        payload["checks"],
                    )

    def test_every_worker_has_an_explicit_buildable_container_image(self):
        manifest = json.loads((ROOT / "deploy" / "odei-deployment.json").read_text(encoding="utf-8"))
        for worker in manifest["application"]["workers"]:
            with self.subTest(worker=worker.get("name")):
                dockerfile = worker.get("dockerfile")
                self.assertIsInstance(dockerfile, str)
                self.assertTrue((ROOT / dockerfile).is_file())
                self.assertTrue(worker.get("entrypoint"))

    def test_model_report_distinguishes_implemented_and_unimplemented_adapters(self):
        result = self.run_checker("--models", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        models = {item["provider"]: item for item in json.loads(result.stdout)}
        self.assertEqual(models["openai"]["status"], "native-adapter")
        self.assertEqual(models["anthropic"]["status"], "native-adapter")
        self.assertEqual(models["ollama-desktop"]["status"], "local-desktop-runtime")
        self.assertEqual(models["google-gemini"]["status"], "adapter-not-implemented")
        self.assertEqual(models["deepseek"]["status"], "compatible-transport-adapter-provider-validation-required")
        self.assertEqual(models["custom"]["status"], "compatible-transport-adapter-provider-validation-required")
        self.assertEqual(models["litellm"]["status"], "compatible-transport-adapter-provider-validation-required")

    def test_every_api_example_environment_variable_is_classified(self):
        example = (ROOT / "apps" / "api" / ".env.example").read_text(encoding="utf-8")
        manifest = json.loads((ROOT / "deploy" / "odei-deployment.json").read_text(encoding="utf-8"))
        declared = set(manifest["secrets"]["server_side_only"]) | set(
            manifest["secrets"]["server_configuration_only"]
        )
        keys = {
            line.split("=", 1)[0]
            for line in example.splitlines()
            if line and not line.lstrip().startswith("#") and "=" in line
        }
        self.assertTrue(keys, "API environment example must declare runtime configuration")
        self.assertEqual(keys - declared, set(), "Unclassified API environment variables")
        self.assertEqual(declared & keys, keys)

    def test_manifest_declares_all_sensitive_runtime_configuration(self):
        manifest = json.loads((ROOT / "deploy" / "odei-deployment.json").read_text(encoding="utf-8"))
        secrets = manifest["secrets"]
        self.assertTrue({
            "GEMINI_API_KEY",
            "MAC_PROVIDER_CONNECTION_ENCRYPTION_KEY_B64",
            "PATCH_APPROVAL_PRIVATE_KEY_B64",
            "GITHUB_APP_PRIVATE_KEY_B64",
            "MAD_METRICS_TOKEN",
            "NEXUS_CAPABILITY_PROFILES_JSON",
            "NEXUS_MCP_SERVERS_JSON",
        }.issubset(set(secrets["server_side_only"])))
        self.assertTrue({
            "MONGODB_DATABASE", "AUTH_ALLOWED_CLIENT_IDS", "CORS_ALLOWED_ORIGINS",
            "EXECUTION_RUNTIME_PATH", "EXECUTION_WORKSPACE_ROOT", "GITHUB_APP_ID",
        }.issubset(set(secrets["server_configuration_only"])))

    def test_invalid_manifest_fails_closed(self):
        bad = ROOT / "deploy" / ".invalid-readiness-test.json"
        try:
            bad.write_text(json.dumps({"schema_version": 999}), encoding="utf-8")
            result = self.run_checker("--manifest", str(bad), "--json")
            self.assertEqual(result.returncode, 2)
            self.assertIn("Unsupported", result.stderr)
        finally:
            bad.unlink(missing_ok=True)

    def test_static_package_is_credential_free_and_provider_branded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = root / "dist"
            dist.mkdir()
            (dist / "index.html").write_text("<html></html>", encoding="utf-8")
            (dist / "assets").mkdir()
            (dist / "assets" / "app.js").write_text("console.log('odei')", encoding="utf-8")
            output = root / "odei.zip"
            result = subprocess.run(
                [sys.executable, str(PACKAGER), "--provider", "namecheap-shared",
                 "--dist", str(dist), "--output", str(output), "--base-path", "/"],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            with zipfile.ZipFile(output) as archive:
                names = archive.namelist()
                self.assertIn("index.html", names)
                self.assertIn("ODEI_DEPLOYMENT_README.txt", names)
                metadata = json.loads(archive.read("odei-static-deployment.json"))
                self.assertFalse(metadata["api_and_workers_included"])
                self.assertFalse(metadata["secrets_included"])

    def test_static_package_rejects_secret_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = root / "dist"
            dist.mkdir()
            (dist / "index.html").write_text("<html></html>", encoding="utf-8")
            (dist / ".env").write_text("SECRET=must-not-ship", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(PACKAGER), "--provider", "bluehost-shared",
                 "--dist", str(dist), "--output", str(root / "bad.zip")],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("credential-like", result.stderr)

    def test_static_package_rejects_secret_markers_in_public_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = root / "dist"
            dist.mkdir()
            (dist / "index.html").write_text("<html></html>", encoding="utf-8")
            (dist / "assets.js").write_text("const key = 'sk-" + "A" * 28 + "';", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(PACKAGER), "--provider", "generic-static",
                 "--dist", str(dist), "--output", str(root / "bad.zip")],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("credential material", result.stderr)

    def test_unknown_provider_is_rejected_by_argument_parser(self):
        result = self.run_checker("--provider", "imaginary-host")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
