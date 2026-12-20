"""Verify the two finished copies are frame-aligned and each letter cue is visible.
Decode actual published MP4s, including the first and last frame of every cut.
The area from y=410 to y=730 lies outside the subtitle and its lower scrim.
"""
from pathlib import Path
import numpy as np
import sys,subprocess as sp,json,math
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from winter_score import full,subs,TITLES,D,FULL
QA=ROOT/'tests/winter/films'
W,H=384,216
def play(suffix):
    f=D/(TITLES['full']+suffix+'.mp4')
    return sp.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-i',f,
        '-map','0:v:0','-an','-filter_threads','1','-vf',f'scale={W}:{H}:flags=area,format=gray',
        '-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','pipe:1'],stdout=sp.PIPE,bufsize=W*H*5)
def check():
    cues=subs('full')
    mids={(a+b)//2:(txt,style,j) for a,b,txt,style,j in cues}
    scores=[];marks=[];center=[];index=0
    left,right=play(''),play('_无字幕')
    try:
        for i,k in enumerate(full()):
            s=[];u=[]
            for frame in range(k.n):
                x,y=[np.frombuffer(dec.stdout.read(W*H),np.uint8).reshape(H,W) for dec in (left,right)]
                s.append(x[82:146].copy());u.append(y[82:146].copy())
                if index in mids:
                    text,style,j=mids[index]
                    area=slice(8,78) if style=='sign' or j==18 else slice(178,212)
                    # A scrim can only reduce luma. Bright new strokes verify
                    # the printed type actually reached the encoded frame.
                    gain=x[area].astype(np.int16)-y[area]
                    marks.append(dict(frame=index,paragraph=j,text=text,bright_strokes=int((gain>26).sum()),difference=int(gain.max())))
                index+=1
            a=np.stack(s).astype(np.int16);b=np.stack(u).astype(np.int16)
            diff=(a-b).astype('float32')
            center.append(np.mean(diff*diff,axis=(1,2)))
            d=[float(np.mean(np.abs(a[2:-2]-b[2+dt:k.n-2+dt]))) for dt in range(-2,3)]
            scores.append(dict(shot=i+1,name=k.name,offset=int(np.argmin(d))-2,errors=[round(v,4) for v in d]))
            print(i+1,k.name,'offset',scores[-1]['offset'],'err',scores[-1]['errors'],flush=True)
        for dec in (left,right):assert not dec.stdout.read(1) and not dec.wait()
    finally:
        for dec in (left,right):
            dec.stdout.close()
            if dec.poll() is None:dec.kill();dec.wait()
    mse=np.concatenate(center)
    report=dict(frames=index,cuts=len(scores),offsets=scores,subtitles=marks,cues=len(marks),
        worst_frame=int(np.argmax(mse)),lowest_center_psnr=round(10*math.log10(65025/(float(mse.max())+1.e-10)),3),
        center_rms=round(math.sqrt(float(mse.mean())),4),min_strokes=min(v['bright_strokes'] for v in marks))
    (QA/'sync_master.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print({k:v for k,v in report.items()if k not in ('offsets','subtitles')})
    assert index==FULL and len(marks)==len(cues)
    assert report['lowest_center_psnr']>36 and report['min_strokes']>25, 'inspect least visible caption or lowest match'
    assert all(v['offset']==0 for v in scores),[v for v in scores if v['offset']]
if __name__=='__main__':check()

