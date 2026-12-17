from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ANDROID = ROOT / "apps/helper/apps/android"
DESKTOP = ROOT / "apps/helper/apps/desktop"


class UnifiedAppContractTests(unittest.TestCase):
    def test_settings_contract_is_exported_from_aicoder(self) -> None:
        payload = json.loads((ROOT / "shared/contracts/aicoder-settings.json").read_text())
        keys = {row["key"] for row in payload["settings"]}
        for key in {
            "selected_model", "linked_account_providers", "swarm_mode", "workspace_mode",
            "tool_mode", "request_timeout", "max_output_tokens", "approval_mode",
            "runtime_mode", "team_runtime_mode",
        }:
            self.assertIn(key, keys)
        self.assertGreater(len(keys), 20)

    def test_android_is_upgrade_compatible_and_unified(self) -> None:
        gradle = (ANDROID / "app/build.gradle").read_text()
        manifest = (ANDROID / "app/src/main/AndroidManifest.xml").read_text()
        main = (ANDROID / "app/src/main/java/me/ailinux/workspace/MainActivity.java").read_text()
        workspace = (ANDROID / "app/src/main/java/me/ailinux/workspace/WorkspaceActivity.java").read_text()
        self.assertIn("applicationId 'me.ailinux.workspace'", gradle)
        self.assertIn("versionName '3.0.0-alpha.8'", gradle)
        self.assertIn('android:label="AILinux App"', manifest)
        self.assertIn("Sign in with WordPress / password", main)
        self.assertIn("Continue with Google in browser", main)
        self.assertIn("code_challenge_method", main)
        self.assertIn("AI Network · @handle", main)
        self.assertIn("AICoder settings", main)
        self.assertIn("Install / update full AICoder runtime", main)
        self.assertIn("Run AICoder command in Termux", main)
        self.assertIn("aicoder agent ", main)
        self.assertIn("git+https://github.com/derleiti/ai-coder.git", main)
        self.assertIn("class WorkspaceActivity", workspace)

    def test_android_session_uses_keystore(self) -> None:
        secure = (ANDROID / "app/src/main/java/me/ailinux/workspace/SecureStore.java").read_text()
        api = (ANDROID / "app/src/main/java/me/ailinux/workspace/AppApiClient.java").read_text()
        self.assertIn("AndroidKeyStore", secure)
        self.assertIn("AES/GCM/NoPadding", secure)
        self.assertIn("/v1/auth/login", api)
        self.assertIn("/v1/auth/browser/exchange", api)
        self.assertIn("/v1/notify-network/endpoints", api)
        self.assertIn("/v1/client/chat", api)

    def test_desktop_composer_uses_aicoder_primary_and_helper_companion(self) -> None:
        workflow = (ROOT / ".github/workflows/build.yml").read_text()
        primary = (ROOT / "scripts/build_aicoder_primary.py").read_text()
        entry = (ROOT / "scripts/aicoder_primary_entry.py").read_text()
        self.assertIn("upstream/aicoder", workflow)
        self.assertIn("upstream/helper", workflow)
        self.assertIn("build_aicoder_primary.py", workflow)
        self.assertIn("aicoder-primary", primary)
        self.assertIn("from aicoder.cli import main", entry)

    def test_linux_source_launcher_and_assets(self) -> None:
        launcher = (ROOT / "apps/helper/assets/desktop/ailinux-app.desktop").read_text()
        package = json.loads((DESKTOP / "package.json").read_text())
        self.assertIn("Exec=/home/zombie/workspace/ailinux-app/run-source.sh", launcher)
        self.assertIn("Icon=ailinux-app", launcher)
        self.assertIn("Actions=Terminal;Folder;GitHub;", launcher)
        for name in ("ailinux-app.png", "ailinux-app.ico", "ailinux-app-macos-1024.png", "ailinux-app.svg"):
            self.assertTrue((ROOT / "apps/helper/assets/desktop" / name).is_file(), name)
        self.assertEqual(package["build"]["linux"]["icon"], "../../assets/desktop/ailinux-app.png")
        self.assertTrue((ROOT / "run-source.sh").is_file())
        run_source = (ROOT / "run-source.sh").read_text()
        setup_source = (ROOT / "scripts/setup-source.sh").read_text()
        self.assertIn('upstream/aicoder', run_source)
        self.assertIn('upstream/helper', run_source)
        self.assertIn('AILINUX_HELPER_ROOT', run_source)
        self.assertIn('AILINUX_LOOM_ROOT', run_source)
        self.assertIn('-m ailinux_suite --root "$LOOM" gui', run_source)
        self.assertIn('AILINUX_APP_LEGACY_AICODER', run_source)
        self.assertIn('-m aicoder.cli gui', run_source)
        self.assertIn('pip install -e "$AICODER"', setup_source)
        self.assertIn('npm run check', setup_source)

    def test_composer_pins_independent_upstreams(self) -> None:
        lock = json.loads((ROOT / "upstreams.lock.json").read_text())["generated_from"]
        self.assertEqual(lock["aicoder"]["role"], "primary application and tray")
        self.assertEqual(lock["helper"]["role"], "independent device capability companion")
        self.assertTrue((ROOT / ".gitmodules").is_file())
        modules = (ROOT / ".gitmodules").read_text()
        self.assertIn("derleiti/ai-coder.git", modules)
        self.assertIn("derleiti/ailinux-helper.git", modules)

    def test_network_contract_uses_existing_triforce_fabric(self) -> None:
        network = json.loads((ROOT / "shared/contracts/app-network.json").read_text())
        self.assertEqual(network["api"]["network"], "/v1/notify-network")
        self.assertEqual(network["sharing"]["workspace_transport"], "/v1/mcp/node/connect")
        self.assertTrue(network["sharing"]["handle_is_endpoint_address"])


@unittest.skipUnless(sys.platform.startswith("linux") and Path("/usr/bin/python3").is_file(),
                     "requires the Linux source launcher environment")
class SourceLauncherTests(unittest.TestCase):
    def setUp(self) -> None:
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.write("run-source.sh", (ROOT / "run-source.sh").read_text())
        self.write("loom/src/ailinux_suite/__init__.py", "")
        self.write("upstream/aicoder/aicoder/__init__.py", "")
        self.write("loom/pyproject.toml", "[project]\nname = 'fixture'\nversion = '0.0.0'\n")
        for entry, name in [
            ("loom/src/ailinux_suite/__main__.py", "loom"),
            ("upstream/aicoder/aicoder/cli.py", "legacy"),
        ]:
            self.write(entry, "import os\n"
                       f"print('{name}:' + os.environ.get('FIXTURE_PYTHON_MARKER', 'system'))\n")
        self.write("scripts/setup-source.sh", """#!/bin/bash
set -eu
printf '%s\\n' "$AILINUX_APP_PYTHON" >> setup-interpreters
mkdir -p .venv/bin upstream/helper/apps/desktop/node_modules/.bin
cp fixture-venv-python .venv/bin/python
printf '%s\\n' '#!/bin/sh' 'exit 0' > upstream/helper/apps/desktop/node_modules/.bin/electron
chmod +x upstream/helper/apps/desktop/node_modules/.bin/electron
""", executable=True)
        for path, marker in [("fixture-venv-python", "venv"), ("explicit-python", "explicit")]:
            self.write(path, f'''#!/bin/bash
[[ "$1" != -c ]] || exit 0
export FIXTURE_PYTHON_MARKER={marker}
exec "$FIXTURE_HOST_PYTHON" "$@"
''', executable=True)
        self.env = {
            "PATH": os.defpath,
            "HOME": str(self.root),
            "XDG_STATE_HOME": str(self.root / "state"),
            "AILINUX_LOOM_ROOT": str(self.root / "loom"),
            "FIXTURE_HOST_PYTHON": sys.executable,
        }

    def write(self, name: str, content: str, *, executable: bool = False) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        if executable:
            path.chmod(0o755)

    def launch(self, **overrides: str) -> str:
        result = subprocess.run(
            ["bash", "run-source.sh"], cwd=self.root, env=self.env | overrides,
            capture_output=True, text=True, timeout=10,
        )
        log_path = self.root / "state/ailinux-app/source.log"
        log = log_path.read_text() if log_path.is_file() else ""
        self.assertEqual(result.returncode, 0, result.stderr + log)
        return log.splitlines()[-1]

    def test_first_loom_launch_uses_new_venv(self) -> None:
        self.assertEqual(self.launch(), "loom:venv")

    def test_first_legacy_launch_uses_new_venv(self) -> None:
        self.assertEqual(self.launch(AILINUX_APP_LEGACY_AICODER="1"), "legacy:venv")

    def test_warm_launch_skips_setup(self) -> None:
        self.launch()
        self.assertEqual(self.launch(), "loom:venv")
        self.assertEqual((self.root / "setup-interpreters").read_text().splitlines(),
                         ["/usr/bin/python3"])

    def test_first_launch_preserves_explicit_interpreter(self) -> None:
        override = str(self.root / "explicit-python")
        self.assertEqual(self.launch(AILINUX_APP_PYTHON=override), "loom:explicit")
        self.assertEqual((self.root / "setup-interpreters").read_text().splitlines(),
                         [override])


if __name__ == "__main__":
    unittest.main()
