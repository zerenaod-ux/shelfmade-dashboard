"""Build mouthlib.npz for the Doodles cut-out rig (v3, 2026-12-14): REAL mouth shapes of Leo and Mia.
Step 1 (align): ECC affine of each character head in the source episode to the cut-out frame (base.png).
Step 2 (harvest): warp each frame head into base coordinates and save the crop.
Step 3 (select): pick 6 open levels by the height of the dark mouth opening; colour-match each to the base
frame on a skin ring; Mia (other episode, softer) is sharpened. Leo: award-show episode takes; Mia: dice episode.
The three original scripts follow, unchanged, as functions run in order (paths are the ones used on Dec 14)."""

# ---- step 1: analyze.py ----
# import cv2, numpy as np, json
# base=cv2.imread('/tmp/cut/base.png')
# cap=cv2.VideoCapture('/tmp/dsrc/doodles-fake-award-show-dramatic-sigh/final.mp4')
# G=lambda im:cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)
# HEAD={'leo':(150,380,560,820),'mia':(630,480,1010,900)}   # x0,y0,x1,y1 in base coords (face area)
# MOUTH={'leo':(296,420,655,745),'mia':(698,816,710,790)}
# gb=G(base)
# def ecc(fg, who, init=None):
#     x0,y0,x1,y1=HEAD[who]
#     tmpl=gb[y0:y1,x0:x1]
#     warp=np.eye(2,3,dtype=np.float32) if init is None else init.copy()
#     # warp maps template coords -> input coords; input is full frame, so offset
#     warp[0,2]+=x0 if init is None else 0; warp[1,2]+=y0 if init is None else 0
#     crit=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,200,1e-5)
#     try:
#         cc,warp=cv2.findTransformECC(cv2.GaussianBlur(tmpl,(0,0),2),cv2.GaussianBlur(fg,(0,0),2),warp,cv2.MOTION_AFFINE,crit,None,5)
#     except cv2.error:
#         return None,0
#     return warp,cc
# out={'leo':[],'mia':[]}
# prev={'leo':None,'mia':None}
# i=-1
# while True:
#     ok,fr=cap.read()
#     if not ok: break
#     i+=1
#     fg=G(fr)
#     for who in ('leo','mia'):
#         w,cc=ecc(fg,who,prev[who])
#         if w is None or cc<0.85:
#             w,cc=ecc(fg,who,None)
#         if w is None: out[who].append(None); continue
#         prev[who]=w if cc>0.9 else None
#         out[who].append((w.tolist(),float(cc)))
#     if i%60==0: print(i, out['leo'][-1] and round(out['leo'][-1][1],3), out['mia'][-1] and round(out['mia'][-1][1],3), flush=True)
# json.dump(out,open('align.json','w'))

# ---- step 2: harvest.py ----
# import cv2, numpy as np, json
# al=json.load(open('align.json'))
# HEAD={'leo':(150,380,560,820),'mia':(630,480,1010,900)}
# MOUTH={'leo':(296,420,650,750),'mia':(695,820,705,795)}
# cap=cv2.VideoCapture('/tmp/dsrc/doodles-fake-award-show-dramatic-sigh/final.mp4')
# stats={'leo':[],'mia':[]}
# i=-1
# while True:
#     ok,fr=cap.read()
#     if not ok: break
#     i+=1
#     for who in ('leo','mia'):
#         a=al[who][i]
#         if a is None or a[1]<0.95: continue
#         x0,y0,x1,y1=HEAD[who]
#         w=np.array(a[0],np.float32)
#         M=np.vstack([w,[0,0,1]])@np.array([[1,0,-x0],[0,1,-y0],[0,0,1]],np.float32)
#         # map base-full coords -> input coords; output only the head box
#         M2=(M@np.array([[1,0,x0],[0,1,y0],[0,0,1]],np.float32))[:2]
#         crop=cv2.warpAffine(fr,M2,(x1-x0,y1-y0),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
#         mx0,mx1,my0,my1=MOUTH[who]
#         m=cv2.cvtColor(crop[my0-y0:my1-y0,mx0-x0:mx1-x0],cv2.COLOR_BGR2GRAY)
#         dark=(m<70)
#         rows=int((dark.sum(1)>4).sum())
#         frac=float(dark.mean())
#         teeth=float(((m>200)).mean())
#         cv2.imwrite(f'crops/{who}_{i:04d}.png',crop)
#         stats[who].append((i,round(a[1],4),rows,round(frac,4),round(teeth,4)))
# json.dump(stats,open('mouth_stats.json','w'))
# for who in stats:
#     r=np.array(stats[who]); print(who,len(r),'rows pct',np.percentile(r[:,2],[0,25,50,75,90,99,100]))

# ---- step 3: mklib.py (runnable) ----
import cv2, numpy as np, glob, json
base=cv2.imread('/tmp/cut/base.png')
HEAD={'leo':(150,380,560,820),'mia':(630,480,1010,900)}
MASK={'leo':((358,700),(96,60)),'mia':((757,746),(66,38))}
def maskf(who):
    (cx,cy),(a,b)=MASK[who]; m=np.zeros(base.shape[:2],np.float32)
    cv2.ellipse(m,(cx,cy),(a,b),0,0,360,1.0,-1); return cv2.GaussianBlur(m,(0,0),9)
def colormatch(patch,ref,m):
    pl=cv2.cvtColor(patch,cv2.COLOR_BGR2LAB).astype(np.float32); rl=cv2.cvtColor(ref,cv2.COLOR_BGR2LAB).astype(np.float32)
    ring=(m>0.05)&(m<0.5)
    for c in range(3):
        ps,rs=pl[...,c][ring],rl[...,c][ring]
        pl[...,c]=(pl[...,c]-ps.mean())*(rs.std()/(ps.std()+1e-3))+rs.mean()
    return cv2.cvtColor(np.clip(pl,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR)
def height(who,crop):
    x0,y0=HEAD[who][:2]
    if who=='leo': g=cv2.cvtColor(crop[655-y0:752-y0,300-x0:415-x0],cv2.COLOR_BGR2GRAY); c0,c1=25,95
    else: g=cv2.cvtColor(crop[712-y0:790-y0,705-x0:812-x0],cv2.COLOR_BGR2GRAY); c0,c1=20,90
    return int(((g[:,c0:c1]<70).sum(1)>=6).sum())
out={}
for who in ('leo','mia'):
    if who=='leo':
        st={x[0]:x for x in json.load(open('mouth_stats.json'))['leo']}
        fs=[f for f in sorted(glob.glob('crops/leo_*.png')) if int(f[-8:-4])>=110 and st.get(int(f[-8:-4]),(0,0))[1]>0.985]
    else: fs=sorted(glob.glob('xcrops/mia_*.png'))
    if who=='leo':
        pick=[(height(who,cv2.imread(f'crops/leo_{i:04d}.png')),f'crops/leo_{i:04d}.png') for i in (838,804,472,444,752,699)]
    else:
        names=['0630','0237','0975','0543','0303','0600']
        pick=[(height(who,cv2.imread(f)),f) for n in names for f in glob.glob(f'xcrops/mia_*_{n}_*.png')]
    m=maskf(who); x0,y0,x1,y1=HEAD[who]
    pats=[]
    for h,f in pick:
        full=base.copy(); full[y0:y1,x0:x1]=cv2.imread(f)
        full=colormatch(full,base,m)
        if who=='mia':   # the source episode is softer: match the crispness of the base frame
            bl=cv2.GaussianBlur(full,(0,0),2.0); full=cv2.addWeighted(full,1.6,bl,-0.6,0)
        pats.append(full[y0:y1,x0:x1])
    out[who+'_patch']=np.stack(pats); out[who+'_h']=np.array([p[0] for p in pick],np.float32)
    out[who+'_mask']=m[y0:y1,x0:x1]; out[who+'_box']=np.array(HEAD[who])
    print(who,[p[0] for p in pick],[p[1][-14:] for p in pick])
np.savez_compressed('/tmp/cut/assets/mouthlib.npz',**out)
# preview
rows=[]
for who in ('leo','mia'):
    x0,y0,x1,y1=HEAD[who]; m=out[who+'_mask'][...,None]
    ims=[base[y0:y1,x0:x1]]
    for p in out[who+'_patch']:
        ims.append((base[y0:y1,x0:x1]*(1-m)+p*m).astype(np.uint8))
    rows.append(np.hstack([cv2.resize(i[140:420,60:340],(190,190)) for i in ims]))
cv2.imwrite('lib_prev.png',np.vstack(rows))
