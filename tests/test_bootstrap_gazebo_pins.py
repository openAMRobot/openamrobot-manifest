"""Step 2 of the install script: where the tested Gazebo builds come from (#40).

The script runs here with every system command replaced by a small stand-in, up to the start
of step 3. No package is installed, nothing is downloaded and no file outside a temporary
folder is written: the stand-in for sudo redirects /etc and /usr/share into that folder.
This checks the script's decisions only. The install itself is checked by the clean install
workflow.
"""
import fnmatch
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'tools/bootstrap_digital_twin.sh'
PROFILE = ROOT / 'releases/v2.0.0-rc.2-digital-twin.repos'
KEY = '4B63CF8FDE49746E98FA01DDAD19BAB3CBF125EA'
PINS = {
    'ros-jazzy-gz-sim-vendor': '0.0.13-1noble.20261031.125555',
    'ros-jazzy-gz-tools-vendor': '0.0.8-1noble.20261025.230735',
    'ros-jazzy-sdformat-vendor': '0.0.14-1noble.20261031.120928',
}
SNAPSHOT_LIST = 'etc/apt/sources.list.d/oamr-ros-snapshot.list'
SNAPSHOT_KEYRING = 'usr/share/keyrings/oamr-ros-snapshot.gpg'
SNAPSHOT_PREFS = 'etc/apt/preferences.d/oamr-ros-snapshot'
REACHED_STEP_3 = 99
LOCK_LINE = 'LOCK_TARGET=/etc/apt/sources.list.d\n'

# Starts a second run while the first one waits, and keeps what it did and what it did to the files.
SECOND_RUN = r'''
second_run() {
  [ "$T_SECOND_RUN_AT" = "$1" ] || return 0
  export T_SECOND_RUN_AT= T_LOG="$T_STATE/second.log"
  : > "$T_LOG"
  (cd "$T_ROOT" && find etc usr -type f -exec cksum {} + 2> /dev/null | sort) > "$T_STATE/files-before-second"
  bash "$T_SCRIPT" "$T_ROOT/ws2" "$T_PROFILE" > /dev/null 2> "$T_STATE/second.err"
  echo $? > "$T_STATE/second.status"
  (cd "$T_ROOT" && find etc usr -type f -exec cksum {} + 2> /dev/null | sort) > "$T_STATE/files-after-second"
}
'''

STAND_INS = {
    # Runs the command, with /etc and /usr/share paths moved into the temporary folder.
    'sudo': r'''
args=()
for a in "$@"; do
  case "$a" in /etc/*|/usr/share/*) mkdir -p "$(dirname "$T_ROOT$a")"; a="$T_ROOT$a";; esac
  args+=("$a")
done
if [ "$1" = rm ]; then echo "sudo $*" >> "$T_LOG"; fi
exec "${args[@]}"
''',
    'apt-get': r'''
echo "apt-get $*" >> "$T_LOG"
if [ "$1" = update ] && [ "$T_FAULT" = install-and-cleanup-update ] && [ -f "$T_STATE/fault-hit" ]; then exit 55; fi
if [ "$1" = install ]; then
  if [[ "$*" == *ros-jazzy-gz-sim-vendor=* ]]; then
    cat "$T_ROOT/etc/apt/preferences.d/oamr-ros-snapshot" > "$T_STATE/prefs-at-install" 2> /dev/null || true
    (cd "$T_ROOT" && find etc usr -type f 2> /dev/null | sort) > "$T_STATE/files-at-install"
    (second_run pinned-install)
    # $PPID is the install script itself: the stand-in for sudo replaces itself with this one.
    case "$T_FAULT" in
      install|install-and-cleanup-update) touch "$T_STATE/fault-hit"; exit 100;;
      HUP|INT|TERM) kill -s "$T_FAULT" "$PPID"; exit 0;;
    esac
  fi
  for a in "$@"; do
    case "$a" in
      ros-jazzy-*=*) echo "${a#*=}" > "$T_STATE/${a%%=*}";;
      ros-jazzy-gz-sim-vendor|ros-jazzy-gz-tools-vendor|ros-jazzy-sdformat-vendor) echo current > "$T_STATE/$a";;
    esac
  done
fi
''',
    # The newest build is always listed. The tested build is listed by the main index or by the snapshot.
    'apt-cache': r'''
pkg="$2"
echo " $pkg | 9.9.9-1noble.20261212.000000 | http://packages.ros.org/ros2/ubuntu noble/main amd64 Packages"
pinned="$(grep "^$pkg=" "$T_STATE/pins" | cut -d= -f2)"
if [ "$T_MAIN_HAS" = 1 ]; then echo " $pkg | $pinned | http://packages.ros.org/ros2/ubuntu noble/main amd64 Packages"; fi
if [ -f "$T_ROOT/etc/apt/sources.list.d/oamr-ros-snapshot.list" ] && [ "$T_SNAPSHOT_HAS" = 1 ]; then
  echo " $pkg | $pinned | http://snapshots.ros.org/jazzy/2026-11-16/ubuntu noble/main amd64 Packages"
fi
''',
    'dpkg-query': r'''
pkg="${*: -1}"
if [[ "$*" == *db:Status-Status* ]]; then
  [ -f "$T_STATE/$pkg" ] || exit 1
  printf 'installed %s' "$(cat "$T_STATE/$pkg")"
else
  for p in ros-jazzy-gz-sim-vendor ros-jazzy-gz-tools-vendor ros-jazzy-sdformat-vendor; do
    echo "installed: $p $(cat "$T_STATE/$p" 2> /dev/null)"
  done
fi
''',
    'curl': r'''
echo "curl $*" >> "$T_LOG"
(second_run key-download)
[ "$T_CURL_FAILS" = 1 ] && exit 22
out=""
while [ $# -gt 0 ]; do [ "$1" = -o ] && out="$2"; shift; done
echo "stand-in key" > "$out"
''',
    'gpg': r'''
echo "gpg $*" >> "$T_LOG"
if [[ "$*" == *--dearmor* ]]; then
  src="${*: -1}"; out=""
  while [ $# -gt 0 ]; do [ "$1" = -o ] && out="$2"; shift; done
  cp "$src" "$out"
elif [[ "$*" == *--show-keys* ]]; then
  echo "pub:-:4096:1:AD19BAB3CBF125EA:1:::::::scESC:"
  echo "fpr:::::::::$T_FINGERPRINT:"
  echo "fpr:::::::::0000000000000000000000000000000000000001:"
fi
''',
    'apt-mark': 'echo "apt-mark $*" >> "$T_LOG"\nif [ "$1" = hold ] && [ "$T_FAULT" = hold ]; then exit 7; fi\n',
    'add-apt-repository': 'exit 0\n',
    'dpkg': 'exit 0\n',
    'rosdep': 'exit 0\n',
    'vcs': '(second_run step-3)\nexit 99\n',
}


class BootstrapGazeboPinTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        for name in ('bin', 'state', 'root', 'home', 'tmp'):
            (self.tmp / name).mkdir()
        for name, body in STAND_INS.items():
            path = self.tmp / 'bin' / name
            path.write_text('#!/usr/bin/env bash\n' + SECOND_RUN + body.lstrip('\n'), encoding='utf-8')
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
        (self.tmp / 'state/pins').write_text(''.join(f'{k}={v}\n' for k, v in PINS.items()), encoding='utf-8')
        (self.tmp / 'log').write_text('', encoding='utf-8')
        # The script under test, with one change: the lock is on a temporary folder, so a test never waits for, or
        # blocks, a real installation on this machine.
        text = SCRIPT.read_text(encoding='utf-8')
        (self.tmp / 'lock').mkdir()
        self.script = self.tmp / 'bootstrap.sh'
        self.script.write_text(text.replace(LOCK_LINE, f"LOCK_TARGET={self.tmp / 'lock'}\n"), encoding='utf-8')

    def tearDown(self):
        self._tmp.cleanup()

    def run_script(self, *, strict=True, main_has=False, snapshot_has=True, fingerprint=KEY, curl_fails=False, fault='', second_run_at=''):
        env = {
            'PATH': f"{self.tmp / 'bin'}:{os.environ['PATH']}",
            'HOME': str(self.tmp / 'home'),
            'T_LOG': str(self.tmp / 'log'),
            'T_STATE': str(self.tmp / 'state'),
            'T_ROOT': str(self.tmp / 'root'),
            'T_MAIN_HAS': '1' if main_has else '0',
            'T_SNAPSHOT_HAS': '1' if snapshot_has else '0',
            'T_FINGERPRINT': fingerprint,
            'T_CURL_FAILS': '1' if curl_fails else '0',
            'T_FAULT': fault,
            'T_SECOND_RUN_AT': second_run_at,
            'T_SCRIPT': str(self.script),
            'T_PROFILE': str(PROFILE),
            'TMPDIR': str(self.tmp / 'tmp'),
        }
        if strict:
            env['OAMR_GZ_PIN'] = 'strict'
        (self.tmp / 'log').write_text('', encoding='utf-8')
        result = subprocess.run(
            ['bash', str(self.script), str(self.tmp / 'ws'), str(PROFILE)],
            env=env, capture_output=True, text=True, timeout=120, check=False,
        )
        calls = (self.tmp / 'log').read_text(encoding='utf-8').splitlines()
        return result, calls

    def installed(self):
        return {p: (self.tmp / 'state' / p).read_text(encoding='utf-8').strip()
                for p in PINS if (self.tmp / 'state' / p).exists()}

    def assert_no_snapshot_left(self):
        self.assertFalse((self.tmp / 'root' / SNAPSHOT_LIST).exists(), 'the snapshot apt source must be removed again')
        self.assertFalse((self.tmp / 'root' / SNAPSHOT_KEYRING).exists(), 'the snapshot key must be removed again')
        self.assertFalse((self.tmp / 'root' / SNAPSHOT_PREFS).exists(), 'the snapshot apt preference must be removed again')

    def pinned_install(self, calls):
        return [c for c in calls if c.startswith('apt-get install') and all(f'{p}={v}' in c for p, v in PINS.items())]

    def test_builds_gone_from_the_index_come_from_the_snapshot(self):
        result, calls = self.run_script(strict=True)
        self.assertEqual(result.returncode, REACHED_STEP_3, result.stdout + result.stderr)
        self.assertEqual(self.installed(), PINS)
        self.assertEqual(len(self.pinned_install(calls)), 1)
        self.assertIn('apt-mark hold ' + ' '.join(PINS), calls)
        self.assertTrue(any(f'search=0x{KEY}' in c for c in calls if c.startswith('curl')), 'the key is fetched by its full fingerprint')
        self.assertIn('ROS snapshot of 2026-11-16', result.stdout)
        self.assert_no_snapshot_left()

    def test_the_gazebo_libraries_come_from_the_snapshot_too_but_not_gz_ros2_control(self):
        result, _ = self.run_script(strict=True)
        self.assertEqual(result.returncode, REACHED_STEP_3, result.stdout + result.stderr)
        fields = dict(line.split(': ', 1) for line in
                      (self.tmp / 'state/prefs-at-install').read_text(encoding='utf-8').splitlines() if line)
        self.assertEqual(fields.get('Pin'), 'origin snapshots.ros.org')
        self.assertGreater(int(fields.get('Pin-Priority', 0)), 1000, 'above 1000, so apt may also downgrade')

        def from_snapshot(package):
            return any(fnmatch.fnmatchcase(package, pattern) for pattern in fields['Package'].split())

        for package in (*PINS, 'ros-jazzy-gz-transport-vendor', 'ros-jazzy-gz-physics-vendor', 'ros-jazzy-gz-sensors-vendor'):
            self.assertTrue(from_snapshot(package), package)
        for package in ('ros-jazzy-gz-ros2-control', 'ros-jazzy-ros-gz-sim', 'ros-jazzy-navigation2'):
            self.assertFalse(from_snapshot(package), package)

    def test_a_second_run_needs_neither_index_nor_snapshot(self):
        self.run_script(strict=True)
        result, calls = self.run_script(strict=True, snapshot_has=False, curl_fails=True)
        self.assertEqual(result.returncode, REACHED_STEP_3, result.stdout + result.stderr)
        self.assertIn('already installed', result.stdout)
        gazebo_installs = [c for c in calls if c.startswith('apt-get install') and any(w in c for w in ('-vendor', 'gnupg'))]
        self.assertFalse([c for c in calls if c.startswith(('curl', 'gpg'))] + gazebo_installs)
        self.assertIn('apt-mark hold ' + ' '.join(PINS), calls)
        self.assertEqual(self.installed(), PINS)

    def test_builds_still_in_the_index_do_not_touch_the_snapshot(self):
        result, calls = self.run_script(strict=True, main_has=True, curl_fails=True)
        self.assertEqual(result.returncode, REACHED_STEP_3, result.stdout + result.stderr)
        self.assertEqual(self.installed(), PINS)
        self.assertFalse([c for c in calls if c.startswith(('curl', 'gpg'))])
        self.assert_no_snapshot_left()

    def test_a_wrong_key_fingerprint_never_adds_the_source(self):
        for strict in (True, False):
            with self.subTest(strict=strict):
                for path in (self.tmp / 'state').glob('ros-jazzy-*'):
                    path.unlink()
                result, calls = self.run_script(strict=strict, fingerprint='0' * 40)
                self.assertIn('is not ' + KEY, result.stderr)
                self.assertFalse(self.pinned_install(calls))
                self.assert_no_snapshot_left()
                if strict:
                    self.assertEqual(result.returncode, 1)
                    self.assertIn('OAMR_GZ_PIN=strict', result.stderr)
                    self.assertEqual(self.installed(), {})
                else:
                    self.assertEqual(result.returncode, REACHED_STEP_3, result.stdout + result.stderr)
                    self.assertIn('WARNING: installing the current Gazebo Harmonic vendor builds', result.stdout)
                    self.assertEqual(set(self.installed().values()), {'current'})
                    self.assertFalse([c for c in calls if c.startswith('apt-mark hold')], 'current builds are not held')

    def test_a_snapshot_without_the_builds_is_an_error_in_strict_mode_and_a_warning_otherwise(self):
        result, calls = self.run_script(strict=True, snapshot_has=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn('in neither the apt index nor the ROS snapshot of 2026-11-16', result.stderr)
        self.assertEqual(self.installed(), {})
        self.assert_no_snapshot_left()

        result, calls = self.run_script(strict=False, snapshot_has=False)
        self.assertEqual(result.returncode, REACHED_STEP_3, result.stdout + result.stderr)
        self.assertEqual(set(self.installed().values()), {'current'})
        self.assertFalse([c for c in calls if c.startswith('apt-mark hold')])
        self.assert_no_snapshot_left()

    def test_a_failed_key_download_falls_back_as_before(self):
        result, _ = self.run_script(strict=True, curl_fails=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('OAMR_GZ_PIN=strict', result.stderr)
        self.assert_no_snapshot_left()

    def assert_stopped_and_cleaned(self, result, calls, status):
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        # Not vacuous: all three files were there when the fault came.
        self.assertEqual((self.tmp / 'state/files-at-install').read_text(encoding='utf-8').split(),
                         sorted([SNAPSHOT_LIST, SNAPSHOT_KEYRING, SNAPSHOT_PREFS]))
        self.assert_no_snapshot_left()
        self.assertEqual(calls[-1], 'apt-get update', 'the apt index is refreshed after the removal')
        self.assertEqual(list((self.tmp / 'tmp').iterdir()), [], 'the temporary folder of the key is removed')
        self.assertIn(f'stops with status {status}', result.stderr)

    def test_a_failure_after_the_snapshot_is_enabled_cleans_up_and_keeps_its_status(self):
        for fault, status in (('install', 100), ('hold', 7)):
            for strict in (True, False):
                with self.subTest(fault=fault, strict=strict):
                    for path in (self.tmp / 'state').glob('ros-jazzy-*'):
                        path.unlink()
                    result, calls = self.run_script(strict=strict, fault=fault)
                    self.assert_stopped_and_cleaned(result, calls, status)

    def test_an_interruption_after_the_snapshot_is_enabled_cleans_up(self):
        for signal, status in (('HUP', 129), ('INT', 130), ('TERM', 143)):
            with self.subTest(signal=signal):
                result, calls = self.run_script(strict=True, fault=signal)
                self.assert_stopped_and_cleaned(result, calls, status)

    def test_a_failing_cleanup_does_not_hide_the_first_error(self):
        result, calls = self.run_script(strict=True, fault='install-and-cleanup-update')
        self.assert_stopped_and_cleaned(result, calls, 100)
        self.assertIn('the cleanup did not finish', result.stderr)

    def test_a_failure_without_the_snapshot_removes_nothing(self):
        result, calls = self.run_script(strict=True, main_has=True, fault='install')
        self.assertEqual(result.returncode, 100, result.stdout + result.stderr)
        self.assertFalse([c for c in calls if c.startswith('sudo rm')])

    def test_a_file_of_someone_else_stops_the_script_and_is_kept(self):
        for name in (SNAPSHOT_LIST, SNAPSHOT_PREFS, SNAPSHOT_KEYRING):
            with self.subTest(name=name):
                path = self.tmp / 'root' / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('not from this run', encoding='utf-8')
                result, calls = self.run_script(strict=False)
                self.assertEqual(result.returncode, 1)
                self.assertIn(f'/{name} is already there', result.stderr)
                self.assertEqual(calls, [], 'nothing is installed, updated or removed')
                self.assertEqual(path.read_text(encoding='utf-8'), 'not from this run')
                path.unlink()

    def second(self, name):
        return (self.tmp / 'state' / name).read_text(encoding='utf-8')

    def test_a_second_run_stops_and_does_not_touch_the_files_of_the_first(self):
        # key-download: the first run has checked for the files and not written them yet.
        # pinned-install: the first run has written them and needs them.
        for moment, files in (('key-download', 0), ('pinned-install', 3)):
            with self.subTest(moment=moment):
                for path in (self.tmp / 'state').glob('ros-jazzy-*'):
                    path.unlink()
                result, _ = self.run_script(strict=True, second_run_at=moment)
                self.assertEqual(self.second('second.status').strip(), '1', self.second('second.err'))
                self.assertIn('another run of this script', self.second('second.err'))
                self.assertEqual(self.second('second.log'), '', 'the second run installs, updates and removes nothing')
                self.assertEqual(len(self.second('files-before-second').splitlines()), files)
                self.assertEqual(self.second('files-after-second'), self.second('files-before-second'))
                self.assertEqual(result.returncode, REACHED_STEP_3, result.stdout + result.stderr)
                self.assertEqual(self.installed(), PINS)
                self.assert_no_snapshot_left()

    def test_the_lock_is_free_again_after_step_2_and_after_a_failure(self):
        self.run_script(strict=True, second_run_at='step-3')
        self.assertEqual(self.second('second.status').strip(), str(REACHED_STEP_3), self.second('second.err'))
        for path in (self.tmp / 'state').glob('ros-jazzy-*'):
            path.unlink()
        self.assertEqual(self.run_script(strict=True, fault='install')[0].returncode, 100)
        self.assertEqual(self.run_script(strict=True)[0].returncode, REACHED_STEP_3)

    def test_the_lock_is_on_the_apt_source_folder(self):
        # The other tests move the lock. This one makes sure there is a lock to move, and where it is.
        self.assertEqual(SCRIPT.read_text(encoding='utf-8').count(LOCK_LINE), 1)


if __name__ == '__main__':
    unittest.main()
