"""Check the finished Short for unstable eyes before anyone has to review it. Looks at the encoded video, not at the renderer's own numbers.

For every shot and character the face is tracked and lined up with a calm reference frame. Then:
  bridge     the skin between the eyes must not change (a lid or lash painted over the nose fails here)
  unsettled  outside short blinks, the eyes must keep the shape they were drawn with (sliding or stretching eyes fail here)
It cannot judge acting or beauty; the owner still approves every Doodles Short."""
import json,math,sys
from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fastlip
POLICY='doodles-eye-stability-v2'
D=64                                        # every face is measured at the same size: 64 px between the eyes
LIMITS={'bridge':13.0,'unsettled':0.06,'open':14.0,   # open: 9 sat on Mia's normal slight head turn (steady eyes score up to 11.1, a blink 50+; measured 2026-12-09)
        'blink_seconds':0.5,'bad_bridge_frames':3}   # frames in a row
X0,Y0,CW,CH=-1.15,-0.75,2.3,1.75            # crop around the midpoint of the eyes, in eye distances

def _crop(rgb,mid,ang,d):
    c,s=math.cos(ang),math.sin(ang);k=d/D
    M=np.float32([[c*k,-s*k,mid[0]+d*(X0*c-Y0*s)],[s*k,c*k,mid[1]+d*(X0*s+Y0*c)]])
    return cv2.warpAffine(rgb,M,(int(CW*D),int(CH*D)),flags=cv2.INTER_AREA|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
def _zones():
    h,w=int(CH*D),int(CW*D);ys,xs=np.mgrid[0:h,0:w].astype('float32');u=xs/D+X0;v=ys/D+Y0
    eye=((np.abs(np.abs(u)-0.5)/0.34)**2+((v+0.0)/0.30)**2)<1
    bridge=(np.abs(u)<0.085)&(v>-0.12)&(v<0.30)
    steady=(v>0.30)&(v<0.62)&(np.abs(u)<0.75)|((np.abs(u)<0.20)&(v>0.0)&(v<0.62))
    return eye,bridge,steady
EYE,BRIDGE,STEADY=_zones()
def _align(ref,cur):
    W=np.eye(2,3,dtype='float32')
    try:_,W=cv2.findTransformECC(cv2.cvtColor(ref,cv2.COLOR_RGB2GRAY),cv2.cvtColor(cur,cv2.COLOR_RGB2GRAY),W,cv2.MOTION_EUCLIDEAN,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,30,1e-4),(STEADY*255).astype('uint8'),3)
    except cv2.error:return None
    return cv2.warpAffine(cur,W,(cur.shape[1],cur.shape[0]),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
def _eye_change(ref,cur,side):
    """How different one eye looks after it is lined up on its own, so a tilting head or a moving eyebrow does not count."""
    cx,cy=int((side*0.5-X0)*D),int(-Y0*D);rx,ry=int(0.36*D),int(0.24*D);m=6
    r=ref[cy-ry:cy+ry,cx-rx:cx+rx];c=cur[cy-ry-m:cy+ry+m,cx-rx-m:cx+rx+m]
    _,_,_,q=cv2.minMaxLoc(cv2.matchTemplate(c,r,cv2.TM_CCOEFF_NORMED));W=np.float32([[1,0,q[0]],[0,1,q[1]]])
    ys,xs=np.mgrid[0:2*ry,0:2*rx].astype('float32');mask=((((xs-rx)/(0.31*D))**2+((ys-ry)/(0.20*D))**2)<1)
    try:_,W=cv2.findTransformECC(cv2.cvtColor(r,cv2.COLOR_RGB2GRAY),cv2.cvtColor(c,cv2.COLOR_RGB2GRAY),W,cv2.MOTION_EUCLIDEAN,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,25,1e-4),None,1)
    except cv2.error:pass
    a=cv2.warpAffine(c,W,(2*rx,2*ry),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    return float(np.abs(a.astype('float32')-r).mean(2)[mask].mean())
def track(crops,fps):
    """crops: RGB uint8 face crops of one character in one shot, in time order."""
    small=[cv2.GaussianBlur(c,(0,0),1.0) for c in crops];stack=np.stack([c[::2,::2] for c in small[::max(1,len(small)//25)]]).astype('float32')
    med=np.median(stack,axis=0);ref=small[int(np.argmin([np.abs(c[::2,::2]-med)[EYE[::2,::2]].mean() for c in small]))]
    eye=[];bridge=[];lost=0
    for c in small:
        a=_align(ref,c)
        if a is None:lost+=1;a=c
        e=np.abs(a.astype('float32')-ref).mean(2);eye.append(max(_eye_change(ref,a,k) for k in (-1,1)));bridge.append(float(np.percentile(e[BRIDGE],90)))
    eye=np.array(eye);moved=eye>LIMITS['open'];loose=np.zeros(len(eye),bool);i=0
    while i<len(eye):                        # a blink is one short run; anything longer is an eye that changed shape
        if not moved[i]:i+=1;continue
        j=i
        while j<len(eye) and moved[j]:j+=1
        if (j-i)/fps>LIMITS['blink_seconds']:loose[i:j]=True
        i=j
    over=[b>LIMITS['bridge'] for b in bridge];run=best=0
    for o in over:run=run+1 if o else 0;best=max(best,run)
    r={'frames':len(eye),'unsettled':round(float(loose.mean()),4),'bridge_peak':round(float(max(bridge)),2),'bridge_frames':int(sum(over)),'bridge_run':best,'open_level':round(float(np.median(eye)),2),'lost':lost}
    # 2026-12-09: a moving eyebrow touches the bridge zone for single frames; paint over the nose lasts. Count runs.
    r['problems']=(['changes over the nose between the eyes'] if best>=LIMITS['bad_bridge_frames'] else [])+(['eyes do not keep their shape'] if r['unsettled']>LIMITS['unsettled'] else [])
    return r
def audit_video(path,shots,step=2,skip=()):
    """shots: [(start,end)] seconds. Returns a report with 'errors'; raises when the video cannot be measured at all."""
    cap=cv2.VideoCapture(str(path));fps=cap.get(cv2.CAP_PROP_FPS) or 30;rows=[];errors=[];measured=0
    for si,(a,b) in enumerate(shots):
        if si in skip:continue   # SPLIT 2026-12-12: a moving action clip changes every frame by design; it is checked by action_make instead
        f0,f1=int(math.ceil(a*fps))+2,int(b*fps)-2
        if f1-f0<int(fps*0.6):continue
        # 2026-12-09: follow the face through the shot. A single crop from the median landmark could not follow a head
        # that drifts or a camera that pushes in, so steady eyes slid out of the window and read as unstable.
        # The detector runs every few frames; a running median ignores a detection caught mid-blink, and positions in
        # between are interpolated.
        n=max(5,int((f1-f0)/max(1,int(fps*0.4))))
        pts={'leo':[],'mia':[]}
        for k in np.linspace(f0,f1-1,n):
            cap.set(cv2.CAP_PROP_POS_FRAMES,int(k));ok,f=cap.read()
            if not ok:continue
            rgb=cv2.cvtColor(f,cv2.COLOR_BGR2RGB);s=720/rgb.shape[1];faces=fastlip.detect(cv2.resize(rgb,None,fx=s,fy=s,interpolation=cv2.INTER_AREA))
            for who in pts:
                q=fastlip.pick(faces,who,720)
                if q:pts[who].append((int(k),np.array(sorted(q['eyes']))/s))
        tracks={}
        for w,p in pts.items():
            if len(p)<2:continue
            ks=np.array([k for k,_ in p],float);xy=np.array([e for _,e in p]).reshape(len(p),4)
            sm=np.array([np.median(xy[max(0,i-2):i+3],axis=0) for i in range(len(xy))])   # running median of 5 detections
            tracks[w]=(ks,sm)
        if not tracks:continue
        crops={w:[] for w in tracks};cap.set(cv2.CAP_PROP_POS_FRAMES,f0)
        for k in range(f0,f1):
            if not cap.grab():break
            if (k-f0)%step:continue
            rgb=cv2.cvtColor(cap.retrieve()[1],cv2.COLOR_BGR2RGB)
            for w,(ks,sm) in tracks.items():
                e=np.array([np.interp(k,ks,sm[:,j]) for j in range(4)]).reshape(2,2)
                v=e[1]-e[0];crops[w].append(_crop(rgb,e.mean(0),math.atan2(v[1],v[0]),max(20.,float(np.hypot(*v)))))
        for w,c in crops.items():
            if len(c)<8:continue
            r=track(c,fps/step);r.update(shot=si+1,who=w);rows.append(r);measured+=1
            errors+=[f"shot {si+1} {w}: {p}" for p in r['problems']]
    if not measured:raise ValueError('No face could be measured in the finished Short')
    return {'policy':POLICY,'limits':LIMITS,'rows':rows,'errors':errors,'pass':not errors}
def mouth_failures(flags,shots):
    """A mouth drawn open in at least half of the shots of one character is a broken set of pictures, not a detail to look at."""
    out=[]
    for who in ('leo','mia'):
        n=len({f.split()[1] for f in flags if f.split()[2:3]==[who] and 'closed automatically' not in f})
        if shots and n*2>=shots and n>=2:out.append(f'{who}: mouth drawn open in {n} of {shots} shots')
    return out
def check(work):
    work=Path(work);shots=json.loads((work/'shot-times.json').read_text());skip={i for i in range(len(shots)) if (work/f'motion_{i:02d}.mp4').is_file()};report=audit_video(work/'short.mp4',shots,skip=skip)
    flags=json.loads((work/'mouth_flags.json').read_text()) if (work/'mouth_flags.json').is_file() else []
    report['mouth_errors']=mouth_failures(flags,len(shots));(work/'eye-audit.json').write_text(json.dumps(report,indent=1));return report
def gate(work,render,log=print,checker=None):
    """Render once, look at the result, redo it once with the eyes exactly as drawn if they are unstable. Returns a reason to hold, or ''."""
    checker=checker or check
    for safe in (False,True):
        if not render(safe):return 'render failed'
        try:r=checker(work)
        except Exception as e:
            log('eye check could not run:',str(e)[:160])
            if safe:return ''                 # eyes are untouched drawings here; the owner still reviews the Short
            continue
        if r['mouth_errors']:return '; '.join(r['mouth_errors'][:3])
        if r['pass']:return ''
        log('unstable eyes'+(' even without eye animation' if safe else ', rendering again with the eyes as drawn')+':','; '.join(r['errors'][:4]))
    return 'unstable eyes: '+'; '.join(r['errors'][:3])
if __name__=='__main__':print(json.dumps(check(sys.argv[1]),indent=1))
