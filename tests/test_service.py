"""Exercise failure and restoration paths without accessing Android devices."""
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('touch_build', ROOT / 'build.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
PROFILE = build.PROFILES['OS4.0.1.0.XOMMIXM']


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.module = self.root / 'module'
        self.module.mkdir()
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ['PATH'],
                        TEST_ROOT=str(self.root), TEST_ROM=PROFILE['rom'], TEST_MODE='480')
        self.write(self.bin / 'getprop', '''case "$1" in
sys.boot_completed) echo 1;; ro.product.device) echo miro;;
ro.build.version.incremental) echo "$TEST_ROM";; esac
''')
        hashes = '\n'.join('  */' + file + ') echo ' + PROFILE[key] + ';;' for file, key in (
            ('focaltech_touch.ko', 'focaltech_sha256'), ('xiaomi_touch.ko', 'xiaomi_touch_sha256'),
            ('libtouchreport_hal.so', 'hal_sha256')))
        self.write(self.bin / 'sha256sum', 'case "$1" in\n' + hashes + '\n*) exit 1;; esac\n')
        self.write(self.bin / 'sleep', '''if [ "$1" = 5 ]; then
 n=$(cat "$TEST_ROOT/loops" 2>/dev/null || echo 0)
 n=$((n+1)); echo "$n" > "$TEST_ROOT/loops"
 [ "$n" -gt 6 ] && exit 1
 if [ "$TEST_CASE" = success ] && [ "$n" -ge 2 ]; then
  cp "$TEST_ROOT/module/status" "$TEST_ROOT/active_status"
  touch "$TEST_ROOT/module/disable"
 fi
fi
''')
        for name in build.TOOLS:
            self.write(self.module / name, '''name=${0##*/}
echo "$name $1" >> "$TEST_ROOT/calls"
if [ "$name" = touchctl ] && [ "$1" = g ]; then
 if [ -e "$TEST_ROOT/game" ]; then cat "$TEST_ROOT/game"; else echo 0; fi
 exit 0
fi
if [ "$name" = touchctl ]; then echo "$1" > "$TEST_ROOT/game"; fi
if [ "$TEST_CASE" = fail ] && [ "$name" = halgame ] && [ "$1" = 1 ]; then exit 1; fi
exit 0
''')

    def write(self, path, text):
        path.write_text('#!/bin/sh\n' + text)
        path.chmod(0o755)

    def prepare(self, mode='480'):
        contents = build.render(PROFILE, mode, {})
        for name, data in contents.items():
            text = data.decode().replace('/data/adb/modules/', str(self.root / 'modules') + '/')
            (self.module / name).write_text(text)

    def run_service(self, case):
        self.env['TEST_CASE'] = case
        return subprocess.run(['sh', str(self.module / 'service.sh')], env=self.env,
                              capture_output=True, text=True, timeout=5)

    def test_three_hal_failures_disable_even_when_kernel_flag_is_one(self):
        self.prepare()
        result = self.run_service('fail')
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = (self.root / 'calls').read_text().splitlines()
        self.assertEqual(calls.count('halgame 1'), 3)
        self.assertTrue((self.module / 'disable').exists())
        self.assertEqual((self.root / 'game').read_text().strip(), '0')
        self.assertIn('halsuper 0', calls)
        self.assertIn('thpctl 0', calls)
        self.assertFalse((self.module / 'runlock').exists())

    def test_normal_modes_report_active_and_restore_on_disable(self):
        for mode in ('240', '480'):
            with self.subTest(mode=mode):
                for name in ('disable', 'status', 'original_mode'):
                    (self.module / name).unlink(missing_ok=True)
                for name in ('loops', 'calls', 'game'):
                    (self.root / name).unlink(missing_ok=True)
                self.prepare(mode)
                result = self.run_service('success')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((self.root / 'active_status').read_text().strip(),
                                 'ACTIVE_CONTROL_PROFILE_' + mode)
                self.assertEqual((self.root / 'game').read_text().strip(), '0')
                calls = (self.root / 'calls').read_text().splitlines()
                if mode == '240':
                    self.assertIn('thpctl 1', calls)
                    self.assertNotIn('halsuper 1', calls)
                else:
                    self.assertIn('halsuper 1', calls)
                self.assertFalse((self.module / 'runlock').exists())

    def test_wrong_rom_rejected_before_device_commands(self):
        self.prepare()
        self.env['TEST_ROM'] = 'unsupported'
        result = self.run_service('success')
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.module / 'disable').exists())
        self.assertFalse((self.root / 'calls').exists())

    def test_enabled_other_mode_rejected_but_disabled_allowed(self):
        self.prepare()
        other = self.root / 'modules' / 'k80_touch_game'
        other.mkdir(parents=True)
        command = ['sh', str(self.module / 'check.sh')]
        result = subprocess.run(command, env=self.env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        (other / 'disable').touch()
        result = subprocess.run(command, env=self.env, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
