"""2026-12-18: the remake run on Kaggle got a 404 for the scene's master picture, because .gitignore hides *.png and a
plain `git add` skipped it without a word. Runs picture_fix.sh with stand-in tools and checks what reaches origin."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PictureFixPushesMaster(unittest.TestCase):
    def test_master_picture_reaches_origin(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            git = lambda *a, cwd=None: subprocess.run(['git', *a], cwd=cwd, check=True, capture_output=True, text=True).stdout
            git('init', '-q', '--bare', '-b', 'master', str(d / 'origin.git'))
            git('clone', '-q', str(d / 'origin.git'), str(d / 'repo'))
            repo, sb = d / 'repo', d / 'repo/doodles_engine/storybook'
            sb.mkdir(parents=True)
            shutil.copy(ROOT / '.gitignore', repo / '.gitignore')
            shutil.copy(ROOT / 'doodles_engine/storybook/picture_fix.sh', sb / 'picture_fix.sh')
            (sb / 'kaggle_stills.sh').write_text('exit 0\n')
            git('config', 'user.name', 't', cwd=repo)
            git('config', 'user.email', 't@example.invalid', cwd=repo)
            git('add', '.', cwd=repo)
            git('commit', '-qm', 'start', cwd=repo)
            git('push', '-q', 'origin', 'HEAD:master', cwd=repo)
            (d / 'work').mkdir()
            (d / 'stills').mkdir()
            (d / 'stills/master_0.png').write_bytes(b'picture')
            (d / 'bin').mkdir()
            for name, body in {'python': 'case "$2" in check) echo "remake: a16_0";; jobs) echo "{}" > "$6";; esac\n',
                               'sleep': 'exit 0\n'}.items():
                p = d / 'bin' / name
                p.write_text('#!/bin/bash\n' + body)
                p.chmod(0o755)
            env = {**os.environ, 'PATH': f"{d / 'bin'}:{os.environ['PATH']}"}
            subprocess.run(['bash', 'doodles_engine/storybook/picture_fix.sh', str(d / 'work'), str(d / 'stills'), 'x1', '1'],
                           cwd=repo, env=env, check=True, capture_output=True)
            pushed = git('ls-tree', '-r', '--name-only', 'master', cwd=d / 'origin.git').split()
            self.assertIn('doodles_engine/cutout/sb/fix/x1/master_0.png', pushed)
            self.assertIn('doodles_engine/cutout/sb/fix/x1/jobs.json', pushed)


if __name__ == '__main__':
    unittest.main()
