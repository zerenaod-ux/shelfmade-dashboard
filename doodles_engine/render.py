"""AnimationDoodles Short renderer: still pictures + two voices -> 1080x1920 video.
Camera push/pull, speaker-follow, speech bounce, word-highlight captions, concept chip, end card, ducked music.
No AI video model needed. Usage: python render.py <workdir>   (workdir holds story.json, shot_XX.png, line_XX_YY.wav)"""
import json,math,os,re,subprocess,sys,wave
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
try:
    import eyes
    if os.environ.get('DOODLES_SAFE_EYES')=='1':eyes=None;print('eyes stay exactly as drawn for this render',flush=True)   # second try after eye_audit found unstable eyes
except Exception as _e:
    eyes=None;print('eyes unavailable:',_e,flush=True)
try:
    import fastlip
except Exception as _e:
    fastlip=None;print('fast mouth unavailable:',_e,flush=True)
from PIL import Image,ImageDraw,ImageFont,ImageFilter
LAND=os.environ.get('DOODLES_LANDSCAPE')=='1'   # full videos: 16:9 pictures, 1920x1080
SHORT=not LAND and os.environ.get('DOODLES_EPISODE_SCENE')!='1'
PERFORMANCE=SHORT and os.environ.get('DOODLES_PERFORMANCE','0')=='1'
W,H,FPS=(1920,1080,30) if LAND else (1080,1920,30)
CAPW=1500 if LAND else 900;CAPY=830 if LAND else 1330;CHIPY=40 if LAND else 150;CAPSZ=64 if LAND else 74;CAPLH=80 if LAND else 92
GAP=0.10;LEAD=0.35;SHOT_TAIL=0.20;END=(0.9 if SHORT else 0.0);SR=24000   # owner 2026-11-10: replies must come fast like real friends (was GAP .24, TAIL .30)
BEAT_GAP={'snap':0.02,'quick':0.07,'normal':0.14,'pause':0.55}   # per-line 'beat' written by the story writer: gap BEFORE this line
FONTS=['/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf','/System/Library/Fonts/Supplemental/Arial Bold.ttf','/System/Library/Fonts/Helvetica.ttc',
       '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
def font(size):
    for f in FONTS:
        try:return ImageFont.truetype(f,size)
        except Exception:pass
    return ImageFont.load_default()

STEADY=os.environ.get('DOODLES_STEADY','1')=='1'   # DOODLES_STEADY: set 0 to bring the old moving camera back
MOVE=os.environ.get('DOODLES_MOVE')=='1'   # subtle head/shoulder motion driven by the voice (full videos; Shorts can opt in)
def head_move(img,tt,e,fg,who_active):
    """Local, feathered warp around each character's head+shoulders: talk bob, tilt and lean for the speaker (strength follows the voice level e), slow breathing sway for the listener."""
    import cv2
    arr=np.asarray(img);Hh,Ww=arr.shape[:2];out=arr
    for who,(cx,cy,S) in fg.items():
        ph=0.0 if who=='leo' else 1.7
        if who==who_active:
            amp=0.30+0.70*min(1.0,e*1.6)
            th=math.radians(1.8)*amp*math.sin(2*math.pi*1.05*tt+ph);dy=0.022*S*amp*math.sin(2*math.pi*2.3*tt+ph);dx=0.030*S*math.sin(2*math.pi*0.65*tt+ph)
        else:
            th=math.radians(0.6)*math.sin(2*math.pi*0.40*tt+ph);dy=0.007*S*math.sin(2*math.pi*0.50*tt+ph);dx=0.008*S*math.sin(2*math.pi*0.30*tt+ph)
        hx=0.85*S;up=1.0*S;dn=2.1*S
        x0=int(max(0,cx-hx));x1=int(min(Ww,cx+hx));y0=int(max(0,cy-up));y1=int(min(Hh,cy+dn))
        if x1-x0<8 or y1-y0<8:continue
        ys,xs=np.mgrid[y0:y1,x0:x1].astype('float32')
        wx=0.5*(1+np.cos(np.pi*np.clip((xs-cx)/hx,-1,1)))
        ry=np.where(ys<cy,(ys-cy)/up,(ys-cy)/dn);wy=0.5*(1+np.cos(np.pi*np.clip(ry,-1,1)))
        w=wx*wy;px,py=cx,cy+1.3*S
        a=-th*w;ca,sa=np.cos(a),np.sin(a)
        rx=xs-px;ry2=ys-py
        sx=px+ca*rx-sa*ry2-w*dx;sy=py+sa*rx+ca*ry2-w*dy
        roi=cv2.remap(out,sx,sy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        if out is arr:out=arr.copy()
        out[y0:y1,x0:x1]=roi
    return Image.fromarray(out) if out is not arr else img
COLOR={'leo':(255,214,90),'mia':(127,224,208)}
FOCUS={'leo':0.30,'mia':0.70,'both':0.50}


def performance_camera(cam,si,tt,active):
    """Framing that keeps BOTH faces visible (zoom at most 1.20, lean at most 0.03 of the width; faces reach about 0.18-0.86 of the image) while still moving."""
    base=1.12 if si%2==0 else 1.17
    side={'leo':-1,'mia':1}.get(active['who'] if active else None,0)
    punch=0.03*max(0.0,1-(tt-active['start'])/0.4)**2 if active else 0.0
    want_x=0.5+0.03*side;want_z=base+(0.02 if active else 0.0)
    if cam.get('psi')!=si:cam['psi']=si;cam['pz']=want_z;cam['px']=want_x   # a new shot is a clean cut
    cam['px']=cam.get('px',0.5)+(want_x-cam.get('px',0.5))*0.12
    cam['pz']=cam.get('pz',base)+(want_z-cam.get('pz',base))*0.12
    return min(1.20,cam['pz']+punch),cam['px'],0.5
def read_wav(p):
    with wave.open(str(p)) as w:
        n=w.getnframes();sr=w.getframerate();a=np.frombuffer(w.readframes(n),dtype='<i2').astype('float32')/32768.0
        if w.getnchannels()>1:a=a.reshape(-1,w.getnchannels()).mean(1)
    if sr!=SR:a=np.interp(np.linspace(0,len(a)-1,int(len(a)*SR/sr)),np.arange(len(a)),a).astype('float32')
    return a
def trim_tail(a,keep=0.06):
    """Cut the silence the voice model leaves after each line (keeps `keep` seconds) so the next person can answer at once. The start is NOT trimmed (mouth video is synced to sample 0)."""
    try:
        loud=np.where(np.abs(a)>0.012)[0]
        if len(loud)==0:return a
        return a[:min(len(a),int(loud[-1])+int(keep*SR))]
    except Exception:return a
def weight(w):return max(1,len(re.findall(r'[aeiouy]+',w.lower())))+(0.6 if re.search(r'[,;:]$',w) else 0)+(0.9 if re.search(r'[.!?…]$',w) else 0)
def wrap(draw,words,fnt,maxw):
    lines=[[]]
    for i,w in enumerate(words):
        t=' '.join(words[j] for j in lines[-1]+[i])
        if lines[-1] and draw.textlength(t,font=fnt)>maxw:lines.append([i])
        else:lines[-1].append(i)
    return lines
class Caption:
    def __init__(self):self.cache={};self.f=font(CAPSZ);self.d=ImageDraw.Draw(Image.new('RGBA',(10,10)))
    def get(self,text,who,active):
        key=(text,who,active)
        if key in self.cache:return self.cache[key]
        words=text.split();lines=wrap(self.d,words,self.f,CAPW)
        lh=CAPLH;h=lh*len(lines)+40;img=Image.new('RGBA',(W,h),(0,0,0,0));d=ImageDraw.Draw(img)
        for li,idxs in enumerate(lines):
            full=' '.join(words[i] for i in idxs);x=(W-d.textlength(full,font=self.f))/2;y=20+li*lh
            for i in idxs:
                col=COLOR.get(who,(255,255,255)) if i==active else (255,255,255)
                d.text((x,y),words[i],font=self.f,fill=col,stroke_width=9,stroke_fill=(15,10,5))
                x+=d.textlength(words[i]+' ',font=self.f)
        self.cache[key]=img
        if len(self.cache)>400:self.cache.clear()
        return img
def chip(text):
    f=font(46);d=ImageDraw.Draw(Image.new('RGBA',(10,10)));w=int(d.textlength(text,font=f))+70
    img=Image.new('RGBA',(w,92),(0,0,0,0));dd=ImageDraw.Draw(img)
    dd.rounded_rectangle((0,0,w-1,91),radius=46,fill=(18,32,30,215),outline=(224,189,118,255),width=3)
    dd.text((35,20),text,font=f,fill=(255,236,190));return img
ACTION_BEAT_MAX=3.0
def action_beat_seconds(path):
    """Real length of the action clip (no speed change, so the movement looks natural), at most ACTION_BEAT_MAX seconds."""
    try:
        import cv2 as _cv
        c=_cv.VideoCapture(str(path));n=c.get(_cv.CAP_PROP_FRAME_COUNT);f=c.get(_cv.CAP_PROP_FPS) or 24
        return round(min(ACTION_BEAT_MAX,max(1.0,n/f)),2)
    except Exception:return 0.0
def dialogue_timeline(work):
    work=Path(work);st=json.loads((work/'story.json').read_text())
    if SHORT:
        from dialogue_quality import require_story
        require_story(st)
    shots=st['shots'];t=LEAD;timeline=[];voice=[];seg=[]
    for si,sh in enumerate(shots):
        s0=t;lines=[]
        # ACTION BEAT (owner 2026-12-13): a moving shot first plays its clip with nobody talking, then the lines start on the
        # lip-synced picture. The owner rejected voices over closed mouths; this way every mouth on screen matches the sound.
        _clip=work/f'motion_{si:02d}.mp4'
        if _clip.is_file():t+=action_beat_seconds(_clip)
        for li,ln in enumerate(sh['lines']):
            raw=read_wav(work/f'line_{si:02d}_{li:02d}.wav')
            final_line=si==len(shots)-1 and li==len(sh['lines'])-1
            a=raw if final_line else trim_tail(raw,keep=0.12);d=len(a)/SR
            if li>0 or si>0:t+=BEAT_GAP.get(ln.get('beat'),GAP)-GAP if li>0 else 0   # shots: SHOT_TAIL already; inside a shot: the beat decides the gap (a 'pause' stretches it)
            lines.append({'who':ln['who'],'text':ln['text'],'start':t,'end':t+d,'audio':a,'si':si,'li':li,'feel':ln.get('feel','neutral'),'listener_feel':ln.get('listener_feel')});t+=d+GAP
        t+=SHOT_TAIL-GAP;timeline.append({'start':s0,'end':t,'lines':lines});
    total=t+END
    return st,timeline,total

def build(work):
    work=Path(work);st,timeline,total=dialogue_timeline(work)
    if SHORT:
        from dialogue_quality import require_duration
        require_duration(total,timeline[-1]['lines'][-1]['end'])
    n=int(math.ceil(total*SR));track=np.zeros(n,dtype='float32')
    for sh in timeline:
        for ln in sh['lines']:
            i=int(ln['start']*SR);track[i:i+len(ln['audio'])]+=ln['audio']
    pk=float(np.max(np.abs(track)))or 1.0
    if pk>0.97:track*=0.97/pk
    # speech envelope per frame
    nf=int(total*FPS);env=np.zeros(nf,dtype='float32');hop=SR//FPS
    for f in range(nf):
        seg_=track[f*hop:(f+1)*hop]
        env[f]=math.sqrt(float(np.mean(seg_**2))) if len(seg_) else 0
    ref=float(np.percentile(env[env>0.004],90)) if (env>0.004).any() else 1.0
    env=np.clip(env/ref,0,1.2);k=np.array([.25,.5,.25]);env=np.convolve(env,k,mode='same')
    if os.environ.get('DOODLES_SFX','1')!='0':   # real action sounds mixed under the voices (no music); lip-sync env above stays from the pure voice
        try:
            import sfx_engine;track,_ev=sfx_engine.mix(track,st,timeline,SR,total);print('sfx:',[(e['cue'],round(e['t'],1)) for e in _ev],flush=True)
        except Exception as _ex:print('sfx skipped:',_ex,flush=True)
    wav_path=work/'voice.wav'
    with wave.open(str(wav_path),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((np.clip(track,-1,1)*32767).astype('<i2').tobytes())
    if SHORT:
        (work/'dialogue-timing.json').write_text(json.dumps({'total':total,'last_line_end':timeline[-1]['lines'][-1]['end'],'reaction_seconds':total-timeline[-1]['lines'][-1]['end']},indent=2))
    return st,timeline,total,env,wav_path
def load_lips(work,timeline):
    lips={}
    for sh in timeline:
        for ln in sh['lines']:
            p=work/f"lip_{ln['si']:02d}_{ln['li']:02d}.npz"
            if not p.is_file():continue
            try:
                z=np.load(p);fr=z['frames']
                if len(fr)==0:continue
                x1,y1,x2,y2=[int(v) for v in z['box']];bw,bh=x2-x1,y2-y1
                mask=Image.new('L',(bw,bh),0)
                if 'mc' in z.files:
                    mx_,my_,mw2=[float(v) for v in z['mc']];ImageDraw.Draw(mask).ellipse((mx_-.72*mw2,my_-.42*mw2,mx_+.72*mw2,my_+.62*mw2),fill=255);mask=mask.filter(ImageFilter.GaussianBlur(max(1.5,mw2*.08)))
                else:
                    ImageDraw.Draw(mask).ellipse((bw/2-bw*.43,bh*.73-bh*.23,bw/2+bw*.43,bh*.73+bh*.23),fill=255);mask=mask.filter(ImageFilter.GaussianBlur(3.5))
                lips[(ln['si'],ln['li'])]={'frames':[Image.fromarray(np.ascontiguousarray(f[:,:,::-1])).resize((bw,bh),Image.LANCZOS) for f in fr],'xy':(x1,y1),'mask':mask,'fps':int(z['fps']),'alpha':(z['alpha'] if 'alpha' in z.files else None)}
            except Exception as ex:print('lip file unusable',p.name,ex)
    print('lip-synced lines:',len(lips),flush=True);return lips
def variant_mask(base,vp,face):
    """Real drawn open mouth: align the 'open' picture to the shot (so nose/cheeks do not shift), then use it ONLY inside a tight soft ellipse around the mouth."""
    import cv2
    H,W=base.shape[:2]
    op=np.asarray(Image.open(vp).convert('RGB').resize((W,H),Image.LANCZOS))
    x,y,w,h=face['x'],face['y'],face['w'],face['h']
    try:
        ry0,ry1=int(max(0,y)),int(min(H,y+0.50*h));rx0,rx1=int(max(0,x)),int(min(W,x+w))
        g1=cv2.cvtColor(base[ry0:ry1,rx0:rx1],cv2.COLOR_RGB2GRAY).astype('float32');g2=cv2.cvtColor(op[ry0:ry1,rx0:rx1],cv2.COLOR_RGB2GRAY).astype('float32')
        warp=np.eye(2,3,dtype='float32');_,warp=cv2.findTransformECC(g1,g2,warp,cv2.MOTION_TRANSLATION,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,80,1e-5),None,5)
        if abs(warp[0,2])<0.12*w and abs(warp[1,2])<0.12*h:op=cv2.warpAffine(op,warp,(W,H),flags=cv2.INTER_LINEAR+cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    except Exception as ex:print('align skipped',ex,flush=True)
    g=fastlip.mouth_geom(face);cx,cy,mw=g['cx'],g['cy'],g['mw']
    # exact fit: the mask is where the open picture really differs from the closed one (the real mouth shape + the old closed lips), limited to the mouth window so nose/cheeks never change
    win=np.zeros((H,W),'uint8');cv2.ellipse(win,(int(cx),int(cy+0.58*mw)),(int(1.35*mw),int(0.78*mw)),0,0,360,255,-1)
    df=np.abs(op.astype('int16')-base.astype('int16')).max(2)
    k=(df>26).astype('uint8')*255;k=cv2.bitwise_and(k,win)
    _bl=cv2.GaussianBlur(base,(0,0),max(1.5,0.12*mw)).astype('int16');hp=np.abs(base.astype('int16')-_bl).max(2)
    band=np.zeros((H,W),'uint8');cv2.ellipse(band,(int(cx),int(cy+0.15*mw)),(int(1.35*mw),int(0.50*mw)),0,0,360,255,-1)
    k=cv2.bitwise_or(k,cv2.bitwise_and(((hp>9)*255).astype('uint8'),band))   # the original drawn lip line is always covered
    seed=np.zeros((H,W),'uint8');cv2.ellipse(seed,(int(cx),int(cy+0.18*mw)),(int(0.95*mw),int(0.30*mw)),0,0,360,255,-1)
    k=cv2.bitwise_or(k,seed)   # always cover the old closed lip line
    ks=max(3,int(0.22*mw))|1;k=cv2.morphologyEx(k,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(ks,ks)))
    n,lab,stats,_=cv2.connectedComponentsWithStats(k);cl=lab[min(H-1,int(cy+0.2*mw)),min(W-1,int(cx))]
    if cl>0:k=((lab==cl)*255).astype('uint8')
    ds=max(3,int(0.16*mw))|1;k=cv2.dilate(k,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(ds,ds)))
    k=cv2.bitwise_and(k,win)
    kf=k.astype('float32')/255.0;m=cv2.GaussianBlur(kf,(0,0),max(1.6,0.07*mw));core=cv2.GaussianBlur(kf,(0,0),max(2.0,0.22*mw))
    return {'mask':m.astype('float32'),'open':op,'core':core.astype('float32')}
def render(work):
    work=Path(work);st,timeline,total,env,wav_path=build(work)
    (work/'shot-times.json').write_text(json.dumps([[sh['start'],sh['end']] for sh in timeline]))
    imgs=[Image.open(work/f'shot_{i:02d}.png').convert('RGB') for i in range(len(timeline))]
    lips=load_lips(work,timeline);mflags=[];mgeo={};rigs={};performance_samples=[];outside_delta=0
    if PERFORMANCE:import performance
    geo={};fc={};eg={};life={'leo':eyes.Life(11,total+3),'mia':eyes.Life(23,total+3)} if eyes else {}
    if fastlip and (__import__('os').environ.get('FASTLIP') or any(work.glob('open_*.png')) or (work/'ls_out').is_dir() or PERFORMANCE):
        for si_,im_ in enumerate(imgs):
            try:
                fs_=fastlip.detect(np.asarray(im_))
                for who_ in ('leo','mia'):
                    f_=fastlip.pick(fs_,who_,im_.size[0])
                    if f_ and f_['w']>40:
                        if PERFORMANCE:rigs[(si_,who_)]=performance.rig(np.asarray(im_),f_,who_)
                        g_=fastlip.mouth_geom(f_)
                        try:mgeo[(si_,who_)]=(float(g_['cx']),float(g_['cy']),float(g_['mw']))   # diagnostics only
                        except Exception:pass
                        if eyes:
                            try:eg[(si_,who_)]=eyes.geom(np.asarray(im_),f_)
                            except Exception as ex:print('eye geom failed',ex,flush=True)
                        fc[(si_,who_)]=((f_['x']+f_['w']/2)/im_.size[0],(f_['y']+f_['h']*0.55)/im_.size[1])
                        vp_=work/f'open_{si_:02d}_{who_}.png';cp_=work/f'closed_{si_:02d}_{who_}.png'
                        if cp_.is_file():
                            try:
                                _b=np.asarray(imgs[si_]);_G=variant_mask(_b,cp_,f_);_M=_G['mask'][...,None]
                                imgs[si_]=Image.fromarray((_b.astype('float32')*(1-_M)+_G['open'].astype('float32')*_M).clip(0,255).astype('uint8'))
                                geo[(si_,who_)]={'mask':_G['mask'],'open':_b.copy()};print('closed-mouth swap for shot',si_,who_,flush=True)
                            except Exception as ex:print('closed variant unusable',cp_.name,ex,flush=True)
                        elif vp_.is_file():
                            try:geo[(si_,who_)]=variant_mask(np.asarray(im_),vp_,f_)
                            except Exception as ex:print('variant unusable',vp_.name,ex,flush=True)
                        elif not fastlip.is_open(np.asarray(im_),g_):geo[(si_,who_)]=g_
                        else:
                            try:   # drawn mouth already open: close it ourselves, then the speaking animation can run on it
                                if __import__('os').environ.get('DOODLES_AUTOCLOSE')!='1':raise ValueError('auto-close off (opt-in only)')
                                _c=fastlip.close_mouth(np.asarray(imgs[si_]),g_)
                                if not fastlip.is_open(_c,g_):
                                    imgs[si_]=Image.fromarray(_c);geo[(si_,who_)]=g_;print('MOUTH-CLOSED shot',si_+1,who_,flush=True);mflags.append('shot %d %s (closed automatically)'%(si_+1,who_))
                                else:raise ValueError('still open')
                            except Exception as ex:
                                print('MOUTH-OPEN-FLAG shot',si_+1,who_,ex,flush=True);mflags.append('shot %d %s'%(si_+1,who_))
            except Exception as ex:print('face detect failed',si_,ex,flush=True)
        print('fast mouths ready for',len(geo),'faces',flush=True)
        try:(work/'mouth_flags.json').write_text(json.dumps(mflags))
        except Exception:pass
    if PERFORMANCE:
        missing=[(i,who) for i in range(len(imgs)) for who in ('leo','mia') if (i,who) not in rigs]
        if missing:raise ValueError('Expression performance requires reliable foreground masks for both characters: '+str(missing))
    align={}
    for _p in work.glob('align_*.json'):
        try:
            _z=json.loads(_p.read_text());_s=_p.stem.split('_');_sg=np.array(_z['segs'],dtype='float64');_hz=200;_n=int((_sg[-1,1]+0.5)*_hz);_c=np.zeros(_n)
            for _a,_b,_l in _sg:_c[int(_a*_hz):int(_b*_hz)]=_l
            _k=np.exp(-0.5*((np.arange(-int(0.18*_hz),int(0.18*_hz)+1)/_hz)/0.045)**2);_k/=_k.sum();_c=np.convolve(_c,_k,mode='same')*1.25
            align[(int(_s[1]),int(_s[2]))]={'c':np.clip(_c,0,1),'hz':_hz}
        except Exception as ex:print('align file unusable',_p.name,ex,flush=True)
    print('aligned lines:',len(align),flush=True)
    facegeo={}
    # SPLIT (owner 2026-12-12): action shots play a moving clip of Leo and Mia (motion_SS.mp4, made from this shot's picture).
    # Nothing is drawn on those frames (no mouths, eyes or rig) and the camera holds the full picture; talking shots stay as before.
    MOTION={};MOTION_FPS={}
    for _si in range(len(imgs)):
        _mp=work/f'motion_{_si:02d}.mp4'
        if not _mp.is_file():continue
        try:
            import cv2 as _cv
            _cap=_cv.VideoCapture(str(_mp));_fr=[]
            while True:
                _ok,_f=_cap.read()
                if not _ok:break
                _fr.append(Image.fromarray(_cv.cvtColor(_f,_cv.COLOR_BGR2RGB)).resize(imgs[_si].size,Image.LANCZOS))
            if len(_fr)>=12:MOTION[_si]=_fr;MOTION_FPS[_si]=_cap.get(_cv.CAP_PROP_FPS) or 24
        except Exception as _e:print('motion clip skipped',_si,_e,flush=True)
    print('moving shots:',sorted(MOTION),flush=True)
    ls_clips={}
    _lj=work/'ls_in'/'jobs.json'
    if (work/'ls_out').is_dir() and _lj.is_file():
        import cv2 as _cv
        for _j in json.loads(_lj.read_text())['jobs']:
            _p=work/'ls_out'/f"{_j['key']}.mp4"
            if not _p.is_file():continue
            try:
                _wx0,_wy0,_wx1,_wy1=_j['win'];_s=512.0/_j['side'];_ww,_wh=_wx1-_wx0,_wy1-_wy0
                _cap=_cv.VideoCapture(str(_p));_fr=[]
                while True:
                    _ok,_b=_cap.read()
                    if not _ok:break
                    if _b.shape[0]!=512 or _b.shape[1]!=512:_b=_cv.resize(_b,(512,512),interpolation=_cv.INTER_AREA)
                    _sub=_b[int(round((_wy0-_j['y0'])*_s)):int(round((_wy1-_j['y0'])*_s)),int(round((_wx0-_j['x0'])*_s)):int(round((_wx1-_j['x0'])*_s))]
                    _fr.append(_cv.cvtColor(_cv.resize(_sub,(_ww,_wh),interpolation=_cv.INTER_CUBIC),_cv.COLOR_BGR2RGB))
                if not _fr:continue
                _mk=np.zeros((_wh,_ww),'float32');_cv.ellipse(_mk,(_ww//2,_wh//2),(int(_ww*0.48),int(_wh*0.48)),0,0,360,1.0,-1)
                _mk=_cv.GaussianBlur(_mk,(0,0),max(1.5,0.16*_j['mw']))
                ls_clips[(_j['si'],_j['li'])]={'fr':_fr,'mask':_mk,'xy':(_wx0,_wy0)}
                try:   # diagnostics only (no effect on the picture): where the cloud mouth window sits versus where our own face finder puts the mouth
                    _g=mgeo.get((_j['si'],_j['who']))
                    if _g:print('LSWIN shot',_j['si']+1,_j['who'],'window centre y=%.0f x=%.0f | finder mouth y=%.0f x=%.0f mw=%.0f | dy=%.2f mw'%((_wy0+_wy1)/2,(_wx0+_wx1)/2,_g[1],_g[0],_g[2],((_wy0+_wy1)/2-_g[1])/max(1.0,_g[2])),flush=True)
                except Exception:pass
            except Exception as ex:print('lip-sync clip unusable',_p.name,ex,flush=True)
    if MOVE and _lj.is_file():
        for _j in json.loads(_lj.read_text())['jobs']:facegeo.setdefault(_j['si'],{})[_j['who']]=(_j['x0']+_j['side']/2,_j['y0']+_j['side']/2,float(_j['side']))
    print('cloud lip-sync lines:',len(ls_clips),flush=True)
    def lvl(a,t):
        i=int(t*a['hz'])
        return float(a['c'][i]) if 0<=i<len(a['c']) else 0.0
    def omap(om):
        if align:o=float(min(1.0,max(0.0,(om-0.28)/0.32)))
        else:o=float(min(1.0,max(0.0,(om-0.10)/0.40)))
        return o*o*(3-2*o)
    cap=Caption();explain=int(st.get('explain_shot',4));chip_img=chip(st.get('concept',''));
    silent=work/'silent.mp4'
    ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',str(silent)],stdin=subprocess.PIPE)
    # ONE_SET (owner 2026-11-15): when every shot is the same picture, the camera does the editing: wide on both at the start, in on whoever talks, out between speakers
    try:SINGLE=len(imgs)>1 and (work/'shot_00.png').read_bytes()==(work/'shot_01.png').read_bytes()
    except Exception:SINGLE=False
    first_start=timeline[0]['lines'][0]['start'] if timeline and timeline[0]['lines'] else 0.0
    print('single-set camera:',SINGLE,flush=True)
    mouth={};cam={'z':1.0 if SINGLE else 1.12,'pulse':0.0,'aw':-1,'li':None};fx=0.5;nf=int(total*FPS);end_t=total-END;endfont=font(92);smallfont=font(52)
    for f in range(nf):
        tt=f/FPS
        si=0
        for i,sh in enumerate(timeline):
            if tt>=sh['start']:si=i
        sh=timeline[si];last=si==len(timeline)-1
        D=(sh['end']-sh['start']) + (END if last else 0);u=min(1,max(0,(tt-sh['start'])/D))
        active=None
        for ln in sh['lines']:
            if ln['start']-0.02<=tt<=ln['end']+0.12:active=ln
        tgt=FOCUS.get(active['who'] if active else st['shots'][si].get('focus','both'),0.5);_fy=None
        if active and (si,active['who']) in fc:tgt,_fy=fc[(si,active['who'])]
        if SINGLE and not active:tgt=0.5
        fx+=(tgt-fx)*(0.05 if SINGLE else 0.07)
        e=float(env[min(f+1,len(env)-1)]) if active else 0.0
        # talk-driven camera: wide when quiet, push toward the speaker while talking, punch-in at each line start, pulse on key words
        if active:
            lp=min(1,max(0,(tt-active['start'])/max(active['end']-active['start'],0.01)))
            zt=(1.30 if si%2==0 else 1.24) if STEADY else ((1.30+0.11*lp) if si%2==0 else (1.24+0.12*lp))
            pun=0.055*max(0.0,1-(tt-active['start'])/0.30)**2
            _w=active['text'].split();_ws=[weight(x) for x in _w];_tot=sum(_ws);_p=lp*_tot;_acc=0;_aw=len(_w)-1
            for _i,_wt in enumerate(_ws):
                _acc+=_wt
                if _p<_acc:_aw=_i;break
            if _aw!=cam['aw'] or cam['li']!=(active['si'],active['li']):
                cam['aw']=_aw;cam['li']=(active['si'],active['li'])
                if len(_w[_aw].strip('.,!?;:'))>=6 or re.search(r'[!?]$',_w[_aw]):cam['pulse']=1.0
        else:
            u2=min(1,max(0,(tt-sh['start'])/max(sh['end']-sh['start'],0.01)));zt=1.12+(0.0 if STEADY else 0.04*u2);pun=0.0;cam['aw']=-1;cam['li']=None
        if SINGLE:zt=1.55 if active else (1.0 if (tt<first_start or tt>=end_t-0.25) else 1.2)
        cam['z']+=(zt-cam['z'])*(0.06 if SINGLE else 0.10);cam['pulse']*=0.86
        if STEADY:   # DOODLES_STEADY: no punch-in, no word pulse, no voice-driven zoom or wobble; fixed framing per shot
            z=cam['z']
            fy=((_fy-0.02) if _fy is not None else 0.43-(0.03 if active else 0))
        else:
            z=cam['z']+pun+0.025*cam['pulse']+0.012*e
            fx+=0.004*math.sin(2*math.pi*0.35*tt)*0.15
            fy=((_fy-0.02) if _fy is not None else 0.43-(0.03 if active else 0))-0.004*e+0.004*math.sin(2*math.pi*0.27*tt)
        img=imgs[si];_mv=MOTION.get(si)
        if _mv:   # the clip plays at its own speed only during the silent action beat at the start of the shot
            _k=int((tt-sh['start'])*MOTION_FPS.get(si,24))
            if _k<len(_mv) and (not sh['lines'] or tt<sh['lines'][0]['start']-0.02):img=_mv[_k];z,fx,fy=1.0,0.5,0.5
            else:_mv=None
        _real=bool(active) and isinstance(geo.get((si,active['who'])),dict) and 'open' in geo[(si,active['who'])]
        if _mv:pass   # moving shot: the clip is shown as made
        elif active and (active['si'],active['li']) in ls_clips:
            C=ls_clips[(active['si'],active['li'])];_k=min(len(C['fr'])-1,max(0,int((tt-active['start'])*25+0.5)));_wt=max(0.0,min(1.0,(tt-active['start']+0.02)/0.08,(active['end']+0.12-tt)/0.12))
            _a=np.array(img);_x,_y=C['xy'];_hh,_ww2=C['mask'].shape;_m=(C['mask']*_wt)[...,None]
            _a[_y:_y+_hh,_x:_x+_ww2]=(_a[_y:_y+_hh,_x:_x+_ww2].astype('float32')*(1-_m)+C['fr'][_k].astype('float32')*_m).clip(0,255).astype('uint8');img=Image.fromarray(_a)
        elif active and not _real and (active['si'],active['li']) in lips:
            L=lips[(active['si'],active['li'])];_kf=(tt-active['start'])*L['fps'];k=min(len(L['frames'])-1,max(0,int(_kf)));_k2=min(len(L['frames'])-1,k+1);_tb=min(1.0,max(0.0,_kf-k));_patch=L['frames'][k] if (_k2==k or _tb<0.06) else Image.blend(L['frames'][k],L['frames'][_k2],_tb)
            img=img.copy();a_=1.0 if L['alpha'] is None else float(L['alpha'][min(k,len(L['alpha'])-1)])
            if a_>0.02:img.paste(_patch,L['xy'],L['mask'] if a_>=0.98 else L['mask'].point(lambda v,a_=a_:int(v*a_)))
        elif active and (si,active['who']) in geo:
            raw=float(min(1.0,max(0.0,e)**0.8*1.1));_al=align.get((active['si'],active['li']))
            if _al is not None:raw=lvl(_al,tt-active['start']+0.035)
            om_=mouth.get(active['who'],0.0)
            if _al is not None:om_+=(raw-om_)*0.92
            else:om_+=(raw-om_)*(0.66 if raw>om_ else 0.38)
            mouth[active['who']]=om_;o=omap(om_)
            G=geo[(si,active['who'])]
            if 'mask' in G:
                m_=(G['mask']*(np.clip((G['core']-(0.5+0.45*(1-o))+0.08)/0.08,0,1) if 'core' in G else min(1.0,o)))[...,None];img=Image.fromarray((np.asarray(img).astype('float32')*(1-m_)+G['open']*m_).clip(0,255).astype('uint8'))
            else:img=Image.fromarray(fastlip.apply(np.asarray(img),G,o))
        elif not active and mouth:
            for _w in list(mouth):
                mouth[_w]*=0.62
                if mouth[_w]<0.03:mouth[_w]=0.0;continue
                _G=geo.get((si,_w))
                if isinstance(_G,dict) and 'mask' in _G:
                    _o=omap(mouth[_w])
                    if _o>0.01:
                        m_=(_G['mask']*(np.clip((_G['core']-(0.5+0.45*(1-_o))+0.08)/0.08,0,1) if 'core' in _G else min(1.0,_o)))[...,None];img=Image.fromarray((np.asarray(img).astype('float32')*(1-m_)+_G['open']*m_).clip(0,255).astype('uint8'))
        if eyes and eg and not _mv:
            _arr=None
            for _who in ('leo','mia'):
                _E=eg.get((si,_who))
                if not _E:continue
                if _arr is None:_arr=np.array(img)
                _ex=[ln['start']+0.04 for ln in sh['lines'] if ln['who']==_who and (ln['li']%2==1 or ln['si']%3==0)]
                eyes.apply(_arr,_E,life[_who].blink(tt,_ex))
            if _arr is not None:img=Image.fromarray(_arr)
        if PERFORMANCE and not _mv:
            before=np.asarray(img);after=before;states={}
            for who in ('leo','mia'):
                states[who]=performance.state(tt,who,timeline)
                after=performance.apply(after,rigs[(si,who)],states[who])
            if f%FPS==0:
                mask=np.zeros(before.shape[:2],dtype=bool)
                for who in ('leo','mia'):
                    R=rigs[(si,who)];x0,y0,x1,y1=R['box'];mask[y0:y1,x0:x1]|=R['alpha']>0
                delta=int(np.abs(after.astype('int16')-before.astype('int16'))[~mask].max()) if (~mask).any() else 0
                outside_delta=max(outside_delta,delta)
                performance_samples.append({'time':tt,'shot':si,'states':states,'outside_mask_delta':delta})
                if f%(FPS*5)==0:
                    Image.fromarray(before).save(work/f'performance-before-{f//FPS:03d}.png')
                    Image.fromarray(after).save(work/f'performance-after-{f//FPS:03d}.png')
            img=Image.fromarray(after)
        elif MOVE and facegeo.get(si) and not _mv:img=head_move(img,tt,e,facegeo[si],active['who'] if active else None)
        if PERFORMANCE and not _mv:
            # Keep both faces on screen so the listener's acting can be judged.
            # 2026-12-10 (vidIQ: 66 s of one locked wide shot lost viewers): both faces stay in frame, but every shot cuts to its
            # own framing, the camera leans a little toward the speaker, and each line starts with a small punch-in.
            z,fx,fy=performance_camera(cam,si,tt,active)
        iw,ih=img.size;bw,bh=iw/z,ih/z
        cx=min(max(fx*iw,bw/2),iw-bw/2);cy=min(max(fy*ih,bh/2),ih-bh/2)
        frame=img.resize((W,H),Image.BICUBIC,box=(cx-bw/2,cy-bh/2,cx+bw/2,cy+bh/2)).convert('RGBA')
        if LAND and tt>=end_t:
            a=min(1,(tt-end_t)/0.45);dark=Image.new('RGBA',(W,H),(10,12,16,int(190*a)));frame=Image.alpha_composite(frame,dark)
            d=ImageDraw.Draw(frame);c=st.get('concept','');ins=st.get('insight','')
            def center(text,y,fnt,fill,wmax=900):
                ws=text.split();ls=wrap(d,ws,fnt,wmax)
                for li,idx in enumerate(ls):
                    s=' '.join(ws[i] for i in idx);x=(W-d.textlength(s,font=fnt))/2
                    d.text((x,y+li*(fnt.size+14)),s,font=fnt,fill=fill+(int(255*a),),stroke_width=0)
                return y+len(ls)*(fnt.size+14)
            y=center(c,640,endfont,(255,214,90));y=center(ins,y+50,smallfont,(255,255,255));center('Follow for more  ·  AnimationDoodles',y+120,font(46),(127,224,208))
        else:
            if active:
                ci=cap.get(active['text'],active['who'],-1)
                words=active['text'].split();ws=[weight(w) for w in words];tot=sum(ws);dur=active['end']-active['start'];p=min(max((tt-active['start'])/max(dur,0.01),0),0.999)*tot
                acc=0;aw=len(words)-1
                for i,wt in enumerate(ws):
                    acc+=wt
                    if p<acc:aw=i;break
                ci=cap.get(active['text'],active['who'],aw)
                frame.alpha_composite(ci,(0,CAPY))
            if not SHORT and si>=explain and st.get('concept'):frame.alpha_composite(chip_img,((W-chip_img.size[0])//2,CHIPY))
        ff.stdin.write(frame.convert('RGB').tobytes())
    ff.stdin.close()
    if ff.wait():raise RuntimeError('Doodles frame encoding failed')
    if PERFORMANCE:
        report={'policy':performance.POLICY,'performance_source_sha256':__import__('hashlib').sha256(Path(performance.__file__).read_bytes()).hexdigest(),'source':'dialogue feel and listener reaction','frames':nf,'samples':performance_samples,'outside_masks_max_delta':outside_delta,'human_visual_review_completed':False}
        (work/'performance-report.json').write_text(json.dumps(report,indent=2))
        if outside_delta:raise ValueError('Performance moved pixels outside character masks')
    return silent,wav_path,total
def mix(work,silent,wav_path,total,mood):
    work=Path(work);out=work/'short.mp4'
    music=None;_sfx=os.environ.get('DOODLES_SFX','1')!='0'
    try:
        if _sfx:raise RuntimeError('real sounds only')
        for _p in (Path(__file__).resolve().parent.parent,Path(__file__).resolve().parent,Path.home()/'Documents/Codex/2026-10-12/referenced-chatgpt-conversation-this-is-an/outputs/shelfmade-dashboard'):
            if (_p/'music_lab.py').is_file():sys.path.insert(0,str(_p))
        import music_lab,hashlib
        mood={'tense':'dramatic','hopeful':'warm','suspense':'mysterious','sad':'reflective'}.get(mood,mood);_key=work.name
        _v=[music_lab.track(mood)]+sorted((music_lab.BASE/'music').glob(mood+'_v*.mp3'));_h=int(hashlib.md5(_key.encode()).hexdigest(),16);music=_v[_h%len(_v)];_off=(_h>>8)%50;print('music:',music.name,'start',_off,'s',flush=True)
    except Exception as ex:print('music unavailable:',ex)
    try:
        if _sfx:raise RuntimeError('real sounds only')
        sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
        import music_director
        _st=json.loads((work/'story.json').read_text());_w=sum(len(l.get('text','').split()) for sh in _st.get('shots',[]) for l in sh.get('lines',[]))
        _b=music_director.make_bed('doodles','short',json.dumps(_st)[:4000],total,work/'bed.wav',mood=_st.get('mood'),words=_w,key=work.name)
        if _b:music=Path(_b['path']);_off=0
    except Exception as ex:print('music director skipped:',ex)
    if os.environ.get('DOODLES_SFX','1')!='0':music=None   # real sounds only, no music bed
    if music:
        flt=(f'[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,asplit=2[vo][sc];'
             f'[2:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=0.6,afade=t=in:st=0:d=0.15,afade=t=out:st={total-0.2:.2f}:d=0.2[mu];'
             '[mu][sc]sidechaincompress=threshold=0.03:ratio=3:attack=40:release=500[du];[vo][du]amix=inputs=2:duration=first:dropout_transition=2:normalize=0,alimiter=limit=0.95[a]')
        cmd=['ffmpeg','-v','error','-y','-i',str(silent),'-i',str(wav_path),'-stream_loop','-1','-ss',str(_off),'-i',str(music),'-filter_complex',flt,'-map','0:v','-map','[a]']
    else:
        cmd=['ffmpeg','-v','error','-y','-i',str(silent),'-i',str(wav_path),'-map','0:v','-map','1:a']
    cmd+=['-t',f'{total:.3f}','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',str(out)]
    subprocess.run(cmd,check=True)
    if SHORT:
        from dialogue_quality import verify_encoded
        timing=json.loads((work/'dialogue-timing.json').read_text())
        verify_encoded(work,total,timing['last_line_end'])
    return out
if __name__=='__main__':
    wd=Path(sys.argv[1]);silent,wav,total=render(wd);o=mix(wd,silent,wav,total,json.loads((wd/'story.json').read_text()).get('mood','curious'));print('RENDERED',o,round(total,1),'s')
