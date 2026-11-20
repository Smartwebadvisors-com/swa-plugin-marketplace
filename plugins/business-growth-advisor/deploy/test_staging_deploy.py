"""Exercise the installed helper's control flow without sudo, systemd or a VPS."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SOURCE = Path(__file__).with_name("bga-staging-deploy.sh")
OLD = "1" * 40
NEW = "2" * 40
REQUIREMENTS = "3" * 40


def bash_path(path):
    if os.name == "nt":
        return "/" + path.drive[0].lower() + "/" + "/".join(path.parts[1:])
    return path.as_posix()

COMMANDS = r"""#!/bin/bash
case "${0##*/}" in
  stat)
    case "$3" in
      */staging) echo 0:700 ;;
      */etc-bga) echo 0:750 ;;
      */bga.env) echo 0:600 ;;
      */repository) echo bga_service ;;
      *) echo 0:644 ;;
    esac ;;
  flock) test "${LOCK_BUSY:-0}" = 0 ;;
  runuser) shift 3; "$@" ;;
  python)
    if [[ "$*" == *' pip '* ]]; then
      test "${BAD_PIP:-0}" = 0
    elif [[ "$*" == *' -c '* ]]; then
      test "${BAD_IMPORT:-0}" = 0
    else
      test "${BAD_COMPILE:-0}" = 0
    fi ;;
  git)
    case "$*" in
      *' symbolic-ref '*) echo "${BRANCH:-main}" ;;
      *' status '*)
        [[ "${BAD_STATUS:-0}" == 0 ]] || exit 1
        printf '%s' "${DIRTY:-}" ;;
      *' rev-parse --verify HEAD') cat "$FIXTURE/head" ;;
      *' remote get-url origin') echo https://github.com/Smartwebadvisors-com/swa-plugin-marketplace.git ;;
      *' fetch '*)
        echo fetch >>"$FIXTURE/log"
        test "${BAD_FETCH:-0}" = 0 ;;
      *'FETCH_HEAD^{commit}') echo "$FETCHED" ;;
      *' merge-base '*) test "${DIVERGED:-0}" = 0 ;;
      *'requirements.txt') echo "$REQUIREMENTS" ;;
      *' merge --ff-only --no-edit '*)
        echo merge >>"$FIXTURE/log"
        printf '%s\n' "${@: -1}" >"$FIXTURE/head" ;;
      *) exit 99 ;;
    esac ;;
  systemctl)
    case "$1:$2" in
      show:--property=FragmentPath) echo "$FIXTURE/systemd/$4" ;;
      show:--property=DropInPaths) printf '%s' "${DROP_IN:-}" ;;
      show:--property=NeedDaemonReload) echo "${DAEMON_RELOAD:-no}" ;;
      show:--property=UnitFileState) echo "${UNIT_STATE:-static}" ;;
      show:--property=ActiveState) echo "${ACTIVE_STATE:-inactive}" ;;
      start:*) echo start >>"$FIXTURE/log"; test "${BAD_START:-0}" = 0 ;;
      is-active:*) exit 0 ;;
      stop:bga-api.socket)
        test "$3" = bga-api.service || exit 99
        echo stop >>"$FIXTURE/log" ;;
      *) exit 99 ;;
    esac ;;
  curl) if [[ "${BAD_HEALTH:-0}" == 0 ]]; then echo '{"status":"running"}'; fi ;;
  sleep) : ;;
  *) exit 99 ;;
esac
"""


class StagingDeployTests(unittest.TestCase):
    def setUp(self):
        bash = os.environ.get("BGA_TEST_BASH") or shutil.which("bash")
        if not bash:
            self.skipTest("Bash is unavailable")
        self.bash = bash
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.state = self.root / "staging"
        for name in ("repository/.git", "staging", "etc-bga", "systemd", "bin"):
            (self.root / name).mkdir(parents=True, exist_ok=True)
        self.write("bga.env", "")
        self.write("head", OLD)
        self.write("log", "")
        self.write("staging/requirements.blob", REQUIREMENTS)
        for unit in ("bga-api.service", "bga-api.socket"):
            content = SOURCE.with_name(unit).read_text(encoding="utf-8")
            self.write(f"systemd/{unit}", content)
            self.write(f"staging/{unit}", content)
        for command in ("stat", "flock", "runuser", "python", "git", "systemctl", "curl", "sleep"):
            self.write(f"bin/{command}", COMMANDS).chmod(0o755)

        # Substitute the root guard and fixed system paths in the sandbox copy.
        # Exercise the shipped helper directly on Linux/systemd during host acceptance.
        source = SOURCE.read_text(encoding="utf-8").replace('"$EUID" == 0', '1 == 1')
        for original, replacement in {
            "/opt/bga/repository": "repository",
            "/opt/bga/venv/bin/python": "bin/python",
            "/etc/bga/staging": "staging",
            "/etc/bga/bga.env": "bga.env",
            "/etc/bga": "etc-bga",
            "/etc/systemd/system": "systemd",
        }.items():
            new = bash_path(self.root / replacement)
            if original != "/etc/systemd/system":
                source = source.replace(original, f'"{new}"')
            else:
                source = source.replace(original, new)
        source = source.replace(
            "PATH=/usr/sbin:/usr/bin:/sbin:/bin", 'PATH="$FIXTURE/bin:/usr/bin:/bin"'
        )
        self.helper = self.write("helper.sh", source)

    def write(self, name, content):
        path = self.root / name
        path.write_text(content, encoding="utf-8", newline="\n")
        return path

    def operate(self, operation, revision=NEW, **settings):
        return subprocess.run(
            [self.bash, self.helper.as_posix(), operation],
            env={
                **os.environ,
                "FIXTURE": bash_path(self.root),
                "FETCHED": NEW,
                "REQUIREMENTS": REQUIREMENTS,
                **settings,
            },
            input=(revision + "\n").encode("ascii"),
            capture_output=True,
            timeout=20,
        )

    def logged(self):
        return (self.root / "log").read_text().splitlines()

    def test_prepare_twice_then_start_and_stop(self):
        for _ in range(2):
            prepared = self.operate("prepare")
            self.assertEqual(prepared.returncode, 0, prepared.stderr)
            self.assertIn(b"Staging remains stopped", prepared.stdout)
        self.assertEqual(self.logged(), ["fetch", "merge", "fetch", "merge"])
        self.assertEqual((self.state / "prepared").read_text().strip(), NEW)
        self.assertEqual(self.operate("start").returncode, 0)
        self.assertEqual(self.operate("stop").returncode, 0)
        self.assertEqual(self.logged()[-2:], ["start", "stop"])

    def test_prepare_refuses_unsafe_state_before_merging(self):
        for settings in (
            {"BAD_STATUS": "1"}, {"DIRTY": "?? generated.py"}, {"BRANCH": "feature"},
            {"LOCK_BUSY": "1"}, {"DROP_IN": "override.conf"}, {"ACTIVE_STATE": "active"},
            {"DAEMON_RELOAD": "yes"}, {"UNIT_STATE": "enabled"}, {"BAD_FETCH": "1"}, {"FETCHED": OLD},
            {"DIVERGED": "1"}, {"REQUIREMENTS": NEW}, {"BAD_PIP": "1"}, {"BAD_IMPORT": "1"},
        ):
            with self.subTest(settings=settings):
                self.assertNotEqual(self.operate("prepare", **settings).returncode, 0)
        self.assertNotIn("merge", self.logged())

    def test_failed_prepare_clears_old_marker_and_blocks_start(self):
        self.write("staging/prepared", OLD)
        failed = self.operate("prepare", BAD_COMPILE="1")
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("merge", self.logged())
        self.assertFalse((self.state / "prepared").exists())
        self.assertNotEqual(self.operate("start").returncode, 0)
        self.assertNotIn("start", self.logged())

    def test_start_rejects_other_revision(self):
        self.write("staging/prepared", OLD)
        self.assertNotEqual(self.operate("start").returncode, 0)
        self.assertEqual(self.logged(), [])

    def test_failed_health_or_start_stops_both_units(self):
        self.write("staging/prepared", OLD)
        for settings in ({"BAD_HEALTH": "1"}, {"BAD_START": "1"}):
            with self.subTest(settings=settings):
                self.assertNotEqual(self.operate("start", OLD, **settings).returncode, 0)
                self.assertEqual(self.logged()[-2:], ["start", "stop"])

    def test_stop_works_with_missing_checkout_and_environment_file(self):
        shutil.rmtree(self.root / "repository")
        (self.root / "bga.env").unlink()
        self.assertEqual(self.operate("stop", "").returncode, 0)
        self.assertEqual(self.logged(), ["stop"])

    def test_malformed_revision_and_operation_do_not_run_git_or_systemd_start(self):
        self.assertNotEqual(self.operate("prepare", NEW + ";").returncode, 0)
        self.assertNotEqual(self.operate("restart").returncode, 0)
        self.assertEqual(self.logged(), [])


if __name__ == "__main__":
    unittest.main()
