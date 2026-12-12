"""GitHub runner: uploads the reference picture, starts the motion test on the free Kaggle GPU, waits, saves the clips to motion_test/result."""
import json, os, shutil, subprocess, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent; USER='minddoodles'; KERNEL='doodles-motion-test'
def log(*a): print(time.strftime('%H:%M:%S'),*a,flush=True)
def kg(*a):
    r=subprocess.run([sys.executable,'-c','import sys;from kaggle.cli import main;sys.argv=["kaggle"]+sys.argv[1:];main()',*a],capture_output=True,text=True); return (r.stdout+r.stderr).strip()
w=HERE/'work'; shutil.rmtree(w,ignore_errors=True); ins=w/'in'; ins.mkdir(parents=True)
shutil.copy(ROOT/'data/production/reference-v1/Opening-frame.png',ins/'ref.png')
slug='doodles-motion-'+time.strftime('%d%H%M%S')
(ins/'dataset-metadata.json').write_text(json.dumps({'title':slug.replace('-',' '),'id':f'{USER}/{slug}','licenses':[{'name':'CC0-1.0'}]}))
r=kg('datasets','create','-p',str(ins)); log(r[-150:])
if 'No module' in r or 'Traceback' in r: sys.exit('kaggle tool broken: '+r[-200:])
for _ in range(60):
    if 'ready' in kg('datasets','status',f'{USER}/{slug}').lower(): break
    time.sleep(10)
kd=w/'k'; kd.mkdir(); shutil.copy(HERE/'kernel.py',kd/'kernel.py')
(kd/'kernel-metadata.json').write_text(json.dumps({'id':f'{USER}/{KERNEL}','title':'doodles motion test','code_file':'kernel.py','language':'python','kernel_type':'script','is_private':True,'enable_gpu':True,'enable_internet':True,'dataset_sources':[f'{USER}/{slug}'],'competition_sources':[],'kernel_sources':[],'model_sources':[]}))
sys.path.insert(0,str(ROOT/'doodles_engine')); import kaggle_free
kaggle_free.free(USER,'doodles-make',log)   # stuck in the queue since the morning run gave up
log(kg('kernels','list','--mine','--page-size','20')[-1500:])
for attempt in range(40):   # Kaggle allows 2 GPU sessions at once; wait for a free one (up to ~4 hours)
    r=kg('kernels','push','-p',str(kd)); log(r[-200:])
    if 'Maximum batch GPU session' not in r: break
    time.sleep(360)
t0=time.time()
while True:
    time.sleep(60); s=kg('kernels','status',f'{USER}/{KERNEL}').lower(); log(s[-70:])
    if 'no module' in s or 'traceback' in s: sys.exit('kaggle tool broken: '+s[-200:])
    if 'complete' in s or 'error' in s or 'cancel' in s: break
    if time.time()-t0>5.5*3600: sys.exit('timeout')
dl=w/'dl'; dl.mkdir(); kg('kernels','output',f'{USER}/{KERNEL}','-p',str(dl))
res=HERE/'result'; res.mkdir(exist_ok=True)
for f in list(dl.rglob('*.mp4'))+list(dl.rglob('model.txt'))+list(dl.rglob('*.log')): shutil.copy(f,res/f.name)
log('saved',[p.name for p in res.iterdir()])
