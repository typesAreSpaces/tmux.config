"""Background detection with synthetic process tables; no live server needed."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BackgroundPidTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='tmux background ')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.env = dict(os.environ, PATH=str(self.base) + os.pathsep + os.environ['PATH'])
        self.env['PANE_PIDS'] = '100\n200'
        self.env['PROCESS_TABLE'] = ''
        self.stub('tmux', '''
[ "$*" = 'list-panes -s -t $7 -F #{pane_pid}' ] || exit 1
printf '%s\n' "$PANE_PIDS"
''')
        self.stub('ps', 'printf "%s\\n" "$PROCESS_TABLE"')

    def stub(self, name, body):
        path = self.base / name
        path.write_text('#!/bin/sh\n' + body + '\n')
        path.chmod(0o755)

    def run_script(self, session='$7'):
        result = subprocess.run(
            ['/bin/bash', str(ROOT / 'scripts/background_pids.sh'), session],
            env=self.env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')
        return result.stdout

    def test_session_scope_foreground_and_process_states(self):
        # Deliberately unordered, including a background grandchild, a second
        # pane, nested foreground children, and unrelated/near-matching PIDs.
        self.env['PROCESS_TABLE'] = '''
112 111 110 100 S
100 9 100 100 Ss+
200 9 200 210 Ss
111 110 110 100 S
110 100 110 100 S
210 200 210 210 S+
211 210 210 210 S+
220 200 220 210 S
300 9 300 300 Ss+
310 300 310 300 S
120 100 120 100 T
121 100 121 100 Z
122 100 122 -1 S
123 100 123 0 S
124 1 124 100 S
125 1000 125 100 S
'''
        self.assertEqual(self.run_script(), 'BG 110,111,112 +1')

    def test_one_job_in_each_pane(self):
        self.env['PROCESS_TABLE'] = '''
200 9 200 200 Ss+
220 200 220 200 S
110 100 110 100 S
100 9 100 100 Ss+
'''
        self.assertEqual(self.run_script(), 'BG 110,220')

    def test_nested_shell_waiting_on_foreground_is_not_background(self):
        # Pane shell 100 -> nested shell 110 (own group) -> foreground 120,
        # plus a real background job 130 started from the nested shell.
        self.env['PROCESS_TABLE'] = '''
100 9 100 120 Ss
110 100 110 120 S
120 110 120 120 S+
130 110 130 120 S
'''
        self.assertEqual(self.run_script(), 'BG 130')

    def test_only_first_state_character_is_the_state(self):
        # macOS appends X for traced processes; Linux uses X/t as the state.
        self.env['PROCESS_TABLE'] = '''
100 9 100 100 Ss+
110 100 110 100 SX
111 100 111 100 X
112 100 112 100 t
'''
        self.assertEqual(self.run_script(), 'BG 110')

    def test_no_jobs_or_session(self):
        self.env['PROCESS_TABLE'] = '100 9 100 100 Ss+\n'
        self.assertEqual(self.run_script(), '')
        self.assertEqual(self.run_script(''), '')
        self.assertEqual(self.run_script('$8'), '')
        self.env['PANE_PIDS'] = ''
        self.assertEqual(self.run_script(), '')

    def test_process_or_tmux_failure_is_silent(self):
        self.stub('ps', 'echo unavailable >&2; exit 1')
        self.assertEqual(self.run_script(), '')
        self.stub('tmux', 'echo unavailable >&2; exit 1')
        self.assertEqual(self.run_script(), '')


if __name__ == '__main__':
    unittest.main()
