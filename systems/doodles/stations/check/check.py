"""CHECK station: tests one built video against rules.yml before it may go to review.
Usage: python systems/doodles/stations/check/check.py final.mp4 "<title>"   (needs ffprobe)
Prints each rule with the measured value; exit code 1 when any rule fails."""
import subprocess, sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import rules as R


def seconds(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def judge(secs, title, has_audio, rules):
    words = len([w for w in re.findall(r"[A-Za-z0-9']+", (title or '').split('|')[0])])
    return [
        ('length %s to %s s' % (rules['length_seconds_min'], rules['length_seconds_max']), '%.1f s' % secs,
         rules['length_seconds_min'] <= secs <= rules['length_seconds_max']),
        ('title %s to %s words' % (rules['title_words_min'], rules['title_words_max']), '%d words' % words,
         rules['title_words_min'] <= words <= rules['title_words_max']),
        ('has sound', 'yes' if has_audio else 'no', bool(has_audio)),
    ]


def main(video, title=''):
    kinds = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', video],
                           capture_output=True, text=True).stdout
    res = judge(seconds(video), title, 'audio' in kinds, R.load())
    for rule, got, ok in res: print('PASS' if ok else 'FAIL', '|', rule, '|', got)
    return all(ok for _, _, ok in res)


if __name__ == '__main__':
    sys.exit(0 if main(*sys.argv[1:3]) else 1)
