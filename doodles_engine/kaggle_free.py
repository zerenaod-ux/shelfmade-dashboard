"""Frees a Kaggle GPU slot held by a notebook that is stuck in the queue.
Kaggle allows only 2 GPU sessions at once, and a QUEUED notebook counts. When the Doodles run gives up waiting (no free GPU),
the notebook stayed queued for hours and blocked every later run (Dec 12: doodles-make queued 5+ hours).
Fix: push a tiny CPU-only version under the same name. Kaggle replaces the queued GPU version, so the slot is free again."""
import json, subprocess, sys, tempfile
from pathlib import Path
def kg(*a):
    r = subprocess.run([sys.executable, '-c', 'import sys;from kaggle.cli import main;sys.argv=["kaggle"]+sys.argv[1:];main()', *a], capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()
def free(user, kernel, log=print, only_if_queued=True):
    st = kg('kernels', 'status', f'{user}/{kernel}').lower()
    if only_if_queued and 'queued' not in st: log(f'{kernel}: not queued ({st[-40:]}), left alone'); return False
    d = Path(tempfile.mkdtemp()); (d / 'noop.py').write_text('print("slot released")\n')
    (d / 'kernel-metadata.json').write_text(json.dumps({'id': f'{user}/{kernel}', 'title': kernel.replace('-', ' '), 'code_file': 'noop.py', 'language': 'python',
        'kernel_type': 'script', 'is_private': True, 'enable_gpu': False, 'enable_internet': False, 'dataset_sources': [], 'competition_sources': [], 'kernel_sources': [], 'model_sources': []}))
    log(f'{kernel}: was queued, replaced with a CPU no-op to free the GPU slot: ' + kg('kernels', 'push', '-p', str(d))[-120:]); return True
if __name__ == '__main__':
    for k in sys.argv[2:]: free(sys.argv[1], k)
