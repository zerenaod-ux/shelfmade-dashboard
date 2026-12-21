"""Reads rules.yml (plain key: value lines; numbers become numbers, 'a, b' becomes a list)."""
from pathlib import Path
HERE = Path(__file__).resolve().parent


def load(path=None):
    out = {}
    for line in Path(path or HERE / 'rules.yml').read_text().splitlines():
        line = line.split('#', 1)[0].strip()
        if not line or ':' not in line:
            continue
        k, v = line.split(':', 1); v = v.strip()
        if ',' in v:
            out[k.strip()] = [x.strip() for x in v.split(',')]
        else:
            try: out[k.strip()] = float(v) if '.' in v else int(v)
            except ValueError: out[k.strip()] = v
    return out
