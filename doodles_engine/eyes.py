"""Natural eye life for the still-picture Shorts: clean blinks made from the character's own eyelid. Free, no AI model.
Landmarks come from fastlip.detect (YuNet). Works on the shot picture at its own resolution.

2026-12-08 rewrite (owner: Mia's eyes are not stable, not normal). Evidence from two skipped Shorts: on Mia's turned face the far eye could not be
measured because her lashes meet her hair, so the near eye's wider shape was copied onto it. Each blink then painted a lid over the bridge of the
nose, with a slanted lash line and hair-coloured smears. The glance effect slid the whole eye, outline included, so her eyelid edges kept changing.
Now: each eye is measured on its own; both must fit or NEITHER is touched; a blink lowers a lid in the character's own skin tone along the
measured opening, so nothing outside the eye is painted; the drawn glance is never moved."""
import math,random
import numpy as np,cv2
U=np.linspace(0,1,41)
def _hsv(roi):
    h=cv2.cvtColor(np.ascontiguousarray(roi),cv2.COLOR_RGB2HSV).astype('float32');return h[...,1]/255,h[...,2]/255
def _pupil(V,cx,cy,d):
    """Centre of the thickest dark disc near the landmark. Distance keeps hair and headphones out."""
    dark=(V<0.36).astype('uint8');dt=np.minimum(cv2.distanceTransform(dark,cv2.DIST_L2,5),0.13*d)
    ys,xs=np.mgrid[0:V.shape[0],0:V.shape[1]].astype('float32');r=np.hypot(xs-cx,ys-cy)
    sc=dt-0.18*r;sc[r>0.34*d]=-9
    y,x=np.unravel_index(int(np.argmax(sc)),sc.shape)
    if dt[y,x]<0.03*d:return None
    m=(np.hypot(xs-x,ys-y)<0.12*d)&(dark>0)
    return (float(xs[m].mean()),float(ys[m].mean())) if m.sum()>6 else None
def _measure(rgb,x,y,d):
    """Eye opening as upper and lower lid curves between two corners, or None when the eye cannot be read with confidence."""
    H,W=rgb.shape[:2];R=int(0.62*d)+2;X0,X1=max(0,int(x-R)),min(W,int(x+R));Y0,Y1=max(0,int(y-R)),min(H,int(y+R))
    roi=rgb[Y0:Y1,X0:X1];h,w=roi.shape[:2]
    if h<12 or w<12:return None
    S,V=_hsv(cv2.GaussianBlur(np.ascontiguousarray(roi),(0,0),0.6));pc=_pupil(V,x-X0,y-Y0,d)
    if pc is None:return None
    px,py=pc;ys,xs=np.mgrid[0:h,0:w].astype('float32')
    near=(np.abs(xs-px)<0.60*d)&(np.abs(ys-py)<0.30*d)
    white=((V>0.58)&(S<0.27)&near).astype('uint8')
    n,lab,st,_=cv2.connectedComponentsWithStats(white,connectivity=8)
    disc=(np.hypot(xs-px,ys-py)<0.26*d);sclera=np.zeros((h,w),bool)
    for i in range(1,n):
        c=lab==i
        if st[i,4]>=0.004*d*d and (c&disc).any():sclera|=c
    if sclera.sum()<0.012*d*d:return None
    sx=np.where(sclera.any(0))[0]
    # The iris is darker than the skin around the eye, whatever its brown; skin brightness comes from just under the eye.
    cheek=V[(ys>py+0.26*d)&(ys<py+0.40*d)&(np.abs(xs-px)<0.18*d)];lim=min(0.70,0.80*float(np.median(cheek))) if cheek.size>10 else 0.62
    iris=(V<lim)&(np.hypot((xs-px)/1.0,(ys-py)/1.2)<0.20*d)
    ix=np.where(iris[int(max(0,py-2)):int(py+3)].any(0))[0]
    if len(ix)<4:return None
    body=sclera|iris
    # Columns outside the iris and the white belong to lashes, hair or skin, never to the eye opening.
    lo=int(min(sx[0],ix[0]));hi=int(max(sx[-1],ix[-1]))
    nw=hi-lo+1
    if not 0.26*d<=nw<=0.80*d:return None
    c0=np.arange(lo,hi+1);col=body[:,c0];ok=col.any(0)
    if ok.mean()<0.9:return None
    top=np.where(ok,col.argmax(0),np.nan);bot=np.where(ok,h-1-col[::-1].argmax(0),np.nan);c0=c0[ok];top=top[ok];bot=bot[ok]
    u=(c0-lo)/max(1,nw-1)
    # A lid is a smooth arc: cubic fit with outliers removed; a poor fit means the shape was not an eye.
    def arc(v,deg):
        k=np.ones(len(v),bool)
        for _ in range(3):
            p=np.polyfit(u[k],v[k],deg);e=np.abs(np.polyval(p,u)-v);k=e<=max(1.2,0.045*d)
            if k.sum()<0.6*len(v):return None
        return np.polyval(p,U),float(e[k].mean())
    a,b=arc(top,2),arc(bot,2)
    if a is None or b is None:return None
    T,B=a[0],b[0];mid=(T+B)/2;hh=np.maximum(0,B-T);env=np.clip(4*U*(1-U),0,1)**0.36;hh=np.minimum(hh,hh.max()*env*1.08)   # corners close to a point
    T,B=mid-hh/2,mid+hh/2;height=float(hh.max())
    if not 0.17*d<=height<=0.52*d or not 0.75<=nw/height<=3.2:return None
    if a[1]>0.03*d+0.6 or b[1]>0.03*d+0.6:return None
    line=np.median(np.asarray(roi)[(V<0.30)&disc],axis=0) if ((V<0.30)&disc).any() else np.array([52,30,28])
    return {'x0':X0+lo-0.035*d,'x1':X0+hi+0.035*d,'top':(T+Y0).astype('float32'),'bot':(B+Y0).astype('float32'),'h':height,'lash':np.minimum(line,70).astype('float32')}
def geom(rgb,face):
    """Two eyes. 'fit' is the measured opening; if either eye is unreadable or they do not look like a pair, both stay exactly as drawn."""
    (x1,y1),(x2,y2)=sorted(face['eyes']);d=max(10.0,math.hypot(x2-x1,y2-y1));out=[]
    for x,y in ((x1,y1),(x2,y2)):
        try:fit=_measure(rgb,x,y,d)
        except Exception:fit=None
        out.append({'cx':x,'cy':y,'d':d,'fit':fit,'measured':fit is not None})
    a,b=out[0]['fit'],out[1]['fit']
    if a and b:
        wa,wb=a['x1']-a['x0'],b['x1']-b['x0'];tilt=(y2-y1)/max(1.0,x2-x1)
        level=abs((a['bot'][20]-b['bot'][20])+tilt*(x2-x1))
        pair=0.62<=a['h']/b['h']<=1.6 and 0.5<=wa/wb<=2.0 and a['x1']+0.10*d<b['x0'] and level<0.20*d
    else:pair=False
    if not pair:
        for E in out:E['fit']=None
    return out
def apply(arr,eyes,blink):
    """arr: HxWx3 uint8 (modified in place). blink 0 open..1 closed. Both eyes always get the same lid."""
    if blink<=0.02 or len(eyes)!=2 or any(E.get('fit') is None for E in eyes):return arr
    b=float(min(1.0,blink));b=b*b*(3-2*b);H,W=arr.shape[:2]
    for E in eyes:
        F=E['fit'];d=E['d'];m=0.10*d;x0=max(0,int(F['x0']-m));x1=min(W,int(F['x1']+m)+1)
        y0=max(0,int(F['top'].min()-0.34*d));y1=min(H,int(F['bot'].max()+0.12*d)+1);roi=arr[y0:y1,x0:x1].copy();h,w=roi.shape[:2]
        if h<6 or w<6:continue
        xs=np.arange(x0,x1,dtype='float32');u=(xs-F['x0'])/max(1.0,F['x1']-F['x0']);uc=np.clip(u,0,1)
        # Past the corners the lid travel fades to nothing, so no edge can appear on the nose or the hair.
        fade=np.clip(1-np.maximum(np.maximum(-u,u-1),0)*(F['x1']-F['x0'])/m,0,1);fade=fade*fade*(3-2*fade)
        top=np.interp(uc,U,F['top'])-y0;bot=np.interp(uc,U,F['bot'])-y0;lid=0.055*d
        up=top-lid                                   # skin edge just above the drawn lash line
        edge=up+(np.maximum(bot+0.012*d-up,0))*b*fade
        ys,_=np.mgrid[0:h,0:w].astype('float32');f=roi.astype('float32')
        # Lid skin = this character's own skin just above and just below the eye, averaged smoothly along the eye.
        # Lashes, brows and hair are darker than skin and get no weight, so they can never smear into the lid.
        S_,V_=_hsv(roi);ref=float(np.median(V_[ys>bot+0.03*d])) if (ys>bot+0.03*d).sum()>10 else 0.8;isskin=((V_>0.66*ref)&(S_>0.14)).astype('float32')
        def tone(band):
            wt=(band*isskin).sum(0)+1e-4;c=(f*(band*isskin)[...,None]).sum(0);k=max(1.5,0.16*(F['x1']-F['x0']))
            g=cv2.GaussianBlur(np.concatenate([c,wt[:,None]],axis=1).reshape(1,w,4).astype('float32'),(0,0),k,borderType=cv2.BORDER_REPLICATE)[0];return g[:,:3]/np.maximum(g[:,3:],1e-4),float(wt.sum())
        hi,nh=tone((ys>up-0.14*d)&(ys<up));lo,nl=tone((ys>bot+0.03*d)&(ys<bot+0.12*d))
        if nl<6:continue
        if nh<6:hi=lo
        v=np.clip((ys-up)/np.maximum(bot-up,1),0,1)[...,None];skin=(0.55*hi+0.45*lo)[None]*(1-v)+(0.20*hi+0.80*lo)[None]*v   # mostly the bright skin below: the crease above is in shadow and made the lid look like a patch
        skin=skin*(1.0-0.05*np.sin(math.pi*v))                                # a lid is round: a little darker across its middle
        cov=np.clip(edge-ys+0.5,0,1)*np.clip((ys-up)/max(1.5,0.12*d)+0.5,0,1)*np.clip((edge-up)/1.5,0,1);cov=cv2.GaussianBlur(cov.astype('float32'),(0,0),0.5)[...,None]
        res=f*(1-cov)+skin*cov
        thick=max(0.9,0.026*d)*(0.55+0.45*np.sqrt(np.clip(4*uc*(1-uc),0,1)));inside=np.clip(np.minimum(u-0.03,0.97-u)/0.14,0,1)
        lash=np.clip(1.15-np.abs(ys-edge)/thick,0,1)*inside*min(1.0,b*3)*0.85;lash=cv2.GaussianBlur(lash.astype('float32'),(0,0),0.5)[...,None]
        res=res*(1-lash)+F['lash']*lash
        arr[y0:y1,x0:x1]=np.clip(np.rint(res),0,255).astype('uint8')
    return arr
class Life:
    """Per-character blink timeline, 0 open..1 closed; deterministic from a seed."""
    def __init__(self,seed,total):
        r=random.Random(seed);self.blinks=[];t=r.uniform(0.6,1.6)
        while t<total:
            self.blinks.append(t)
            if r.random()<0.14:self.blinks.append(t+0.30)
            t+=r.uniform(2.3,5.0)
    def blink(self,t,extra=()):
        v=0.0
        for b in list(self.blinks)+list(extra):
            x=t-b
            if x<0 or x>0.30:continue
            v=max(v,x/0.07 if x<0.07 else (1.0 if x<0.10 else max(0.0,1-(x-0.10)/0.15)))
        return v
