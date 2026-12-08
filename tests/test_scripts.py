"""Isolated regression tests; never connect to the user's tmux server."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


def functions_from(relative):
    """Load actual script functions without sourcing helpers or invoking main."""
    source = (ROOT / relative).read_text()
    # All these scripts end with a standalone main call.
    source = source.rsplit('\nmain', 1)[0]
    source = '\n'.join(line for line in source.splitlines()
                       if not line.startswith('source '))
    return source


class ScriptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='tmux review ')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo = self.base / 'config with spaces'
        (self.repo / 'scripts').mkdir(parents=True)
        for name in ('tmux.conf', 'tmux.meta.conf', 'scripts/tmuxThemePicker.sh',
                     'scripts/right_status.sh', 'scripts/right_status_meta.sh'):
            shutil.copy2(ROOT / name, self.repo / name)
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        self.log = self.base / 'tmux.log'
        self.env = dict(os.environ, HOME=str(self.base),
                        PATH=str(self.bin) + os.pathsep + os.environ['PATH'],
                        TMUX_REVIEW_LOG=str(self.log))
        self.stub('tmux', 'printf "%s\\n" "$@" >> "$TMUX_REVIEW_LOG"')

    def stub(self, name, body):
        path = self.bin / name
        path.write_text('#!/bin/sh\n' + body + '\n')
        path.chmod(0o755)

    def bash(self, source):
        result = subprocess.run(['/bin/bash', '-c', source], env=self.env,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def picker(self, *args):
        return subprocess.run(['/bin/bash', str(self.repo / 'scripts/tmuxThemePicker.sh'),
                               *args], env=self.env, text=True, capture_output=True)

    def active_files(self):
        return [(self.repo / name).read_bytes()
                for name in ('tmux.conf', 'scripts/right_status.sh')]

    def test_invalid_theme_does_not_change_files_or_reload(self):
        before = self.active_files()
        for args in ((), ('unknown',)):
            result = self.picker(*args)
            self.assertEqual(result.returncode, 2)
            self.assertIn('Usage:', result.stderr)
            self.assertEqual(before, self.active_files())
        self.assertFalse(self.log.exists())

    def test_all_themes_render_and_preserve_settings(self):
        for theme in ('gruvbox', 'nord', 'tokyo', 'doomone'):
            with self.subTest(theme=theme):
                result = self.picker(theme)
                self.assertEqual(result.returncode, 0, result.stderr)
                config, status = [item.decode() for item in self.active_files()]
                self.assertNotRegex(config + status,
                                    r'\b(?:BG1|FG1|FG_LEFT|BG_LEFT|ALERT|FG_RIGHT[123]|BG_LINE|FG_CURRENT|FG_ACTIVITY|FG_BELL)\b')
                self.assertIn('Enmg@:Dsmg@:Clmg@:Cmg@', config)
                self.assertIn('status-right-length 90', config)
                self.assertIn("right_status.sh '#{session_id}'", config)
                self.assertIn('background_pids.sh', status)
                self.assertIn('display_power.sh', status)
                self.assertTrue(os.access(self.repo / 'scripts/right_status.sh', os.X_OK))
        self.assertEqual(self.log.read_text().splitlines(),
                         ['source-file', str(self.repo / 'tmux.conf')] * 4)

    def test_gruvbox_templates_match_current_files(self):
        before = self.active_files()
        result = self.picker('gruvbox')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(before, self.active_files())

    def test_render_failure_keeps_active_files_and_cleans_temps(self):
        # Fail the second render, after the first has already succeeded.
        self.stub('sed', 'case "$*" in *right_status_meta.sh*) exit 1;; esac\n'
                         'exec /usr/bin/sed "$@"')
        before = self.active_files()
        result = self.picker('nord')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(before, self.active_files())
        self.assertFalse(self.log.exists())
        self.assertEqual(list(self.repo.glob('.tmux.conf.*')), [])
        self.assertEqual(list((self.repo / 'scripts').glob('.right_status.sh.*')), [])

    def test_pid_matching_is_exact(self):
        self.stub('ps', "printf '  PPID ARGS\n  123 vim intended\n  1234 vim unrelated\n'")
        result = subprocess.run(['/bin/bash', str(ROOT / 'scripts/tmux-resurrect/save_command_strategies/ps.sh'),
                                 '123'], env=self.env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'vim intended\n')

    def test_pane_matching_is_exact(self):
        source = functions_from('scripts/tmux-resurrect/scripts/restore.sh')
        self.bash(source + '''
register_existing_pane test 1 10
is_pane_registered_as_existing test 1 10 || exit 1
if is_pane_registered_as_existing test 1 1; then exit 1; fi
register_existing_pane other 1 1
is_pane_registered_as_existing other 1 1 || exit 1
if is_pane_registered_as_existing ther 1 1; then exit 1; fi
''')

    def test_backup_cleanup_handles_spaces_and_keeps_five(self):
        backup = self.base / 'backup files'
        backup.mkdir()
        files = [backup / ('tmux_resurrect_202601%02dT000000.txt' % day)
                 for day in range(1, 9)]
        old = time.time() - 40 * 86400
        for path in files:
            path.write_text('backup')
            os.utime(path, (old, old))
        self.env['TMUX_REVIEW_BACKUP'] = str(backup)
        source = functions_from('scripts/tmux-resurrect/scripts/save.sh')
        self.bash(source + '''
get_tmux_option() { echo 30; }
resurrect_dir() { printf '%s' "$TMUX_REVIEW_BACKUP"; }
RESURRECT_FILE_PREFIX=tmux_resurrect
RESURRECT_FILE_EXTENSION=txt
remove_old_backups
''')
        self.assertEqual(sorted(backup.iterdir()), files[-5:])

    def test_restore_reads_backup_path_with_spaces(self):
        backup = self.base / 'saved session.txt'
        backup.write_text('pane\tsession\t1\n')
        self.env['TMUX_REVIEW_BACKUP'] = str(backup)
        source = functions_from('scripts/tmux-resurrect/scripts/restore.sh')
        output = self.bash(source + '''
last_resurrect_file() { printf '%s' "$TMUX_REVIEW_BACKUP"; }
detect_if_restoring_from_scratch() { :; }
detect_if_restoring_pane_contents() { :; }
restore_pane() { printf '%s\\n' "$1"; }
check_saved_session_exists || exit 1
restore_all_panes
''')
        self.assertEqual(output, 'pane\tsession\t1\n')

    def test_shell_syntax(self):
        files = list(ROOT.rglob('*.sh')) + list(ROOT.rglob('*.tmux'))
        for path in files:
            if not path.is_file():
                continue  # Optional upstream test-helper symlinks may be dangling.
            with self.subTest(script=str(path.relative_to(ROOT))):
                result = subprocess.run(['/bin/bash', '-n', str(path)],
                                        text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
