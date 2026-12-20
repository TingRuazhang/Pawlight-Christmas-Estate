"""Real-time independent decode and timeline QA. Run after the final mux.
No screen capture or interpolation. Validation does not modify the movies.
"""
import json,subprocess as sp,sys,hashlib,time,math,io
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'src'))
from winter_score import D,FULL,subs,voice,TITLES,length,timeline,movie_time
DEST=P/'tests/winter/films'
DEST.mkdir(exist_ok=True,parents=True)
def grab(cmd):return sp.check_output(cmd)
def inspect(src):
    md=json.loads(grab(['ffprobe','-v','error','-show_entries','stream=codec_name,avg_frame_rate,r_frame_rate,width,height,nb_frames,duration,pix_fmt,color_space,color_transfer,color_primaries,sample_rate,channels,start_time,time_base,bit_rate','-of','json',src]))
    v,a=md['streams']
    assert v['codec_name']=='h264' and a['codec_name']=='aac',md
    assert (v['width'],v['height'],v['pix_fmt'])==(1920,1080,'yuv420p') and v['r_frame_rate']==v['avg_frame_rate']=='60/1',md
    assert (v['color_space'],v['color_primaries'],v['color_transfer'])==('bt709',)*3,md
    assert abs(float(a['duration'])-float(v['duration']))<.03,md
    assert abs(float(a['start_time']))<.026 and float(v['start_time'])==0 and a["channels"]==2,md
    pts=grab(['ffprobe','-v','error','-select_streams','v','-show_entries','packet=pts','-of','csv=p=0',src])
    tt=np.sort([int(f.split(b',')[0]) for f in pts.splitlines() if f])
    assert len(tt)==int(v['nb_frames']) and np.array_equal(tt,np.arange(len(tt))*int(v['time_base'].split('/')[1])//60),md
    return md
def sound(src,mode,*,duration_frames=None):
    def music(file):
        return np.frombuffer(grab(['ffmpeg','-nostdin','-xerror','-v','error','-i',file,'-vn','-ar','12000','-ac','1','-f','f32le','pipe:1']),dtype='float32')
    def fingerprint(file):
        return grab(['ffmpeg','-nostdin','-v','error','-i',file,'-map','0:a','-c:a','copy','-f','hash','-hash','sha256','pipe:1']).decode().strip()
    original=P/'audio/star.m4a'
    a=music(original)
    b=music(src)
    if mode=='full':assert fingerprint(src)==fingerprint(original),'changed audio'
    track_frames=length(mode) if duration_frames is None else duration_frames
    off=(FULL-track_frames)*200
    a=a[off:];m=min(len(a),len(b))
    assert m>track_frames*200-480
    from scipy.signal import correlate
    ranks=[]
    for f in (0.03,.25,.5,.75,.9):
        x=int((m-36000)*f)
        xi=a[x:x+36000]
        yi=b[x-96:x+36096]
        cc=correlate(yi,xi,mode='valid',method='fft')
        p=int(np.argmax(cc));r=float(cc[p]/math.sqrt((xi@xi)*(yi[p:p+len(xi)]@yi[p:p+len(xi)])))
        ranks.append([round(x/12000,2),round(r,5),p-96])
    assert min(q[1] for q in ranks)>.965 and max(abs(q[2]) for q in ranks)<48,ranks
    return dict(unchanged_aac=mode=='full',offset_seconds=round(off/12000,6),correlation_12khz=ranks,peak_db=round(20*math.log10(np.max(np.abs(b))),3),rms_db=round(10*math.log10(np.mean(b*b)),3))
def textcheck(mode):
    f=D/'字幕'/(TITLES[mode]+'.srt')
    captions=f.read_text(encoding='utf-8-sig').strip().split('\n\n')
    source=subs(mode);alltext='';end=0
    assert len(captions)==len(source)
    for n,(block,(begin,stop,text,style,p)) in enumerate(zip(captions,source)):
        i,tc,msg=block.split('\n')
        assert int(i)==n+1 and msg==text and tc==movie_time(begin)+' --> '+movie_time(stop)
        assert end<=begin<stop<=length(mode)
        alltext+=msg;end=stop
    if mode=='full':assert ''.join(voice())==alltext
    return dict(valid=True,segments=len(captions),characters=len(alltext),whole_letter=mode=='full')
def decoding(src,mode,label):
    times={};switches=[];head=0
    for j,k in enumerate(timeline(mode)):
        for t in (0,k.n//2,k.n-1):
            times[head+t]=f'{j+1:02} {k.name} f{head+t}'
        if head:switches.append(head)
        head+=k.n
    samples={};lums=[];flicker=[];diffs=[];dark=[];freezes=[]
    width,height=384,216;bytesize=width*height*3
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-i',src,'-map','0:v:0','-an','-filter_threads','1','-vf',f'scale={width}:{height}:flags=area','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    p=sp.Popen(cmd,stdout=sp.PIPE,bufsize=bytesize*4)
    previous=None;idx=0;z=0;longest=0
    while True:
        chunk=p.stdout.read(bytesize)
        if not chunk:break
        assert len(chunk)==bytesize,(len(chunk),idx)
        if idx in times:samples[idx]=Image.frombytes('RGB',(width,height),chunk)
        rgb=np.frombuffer(chunk,'u1').reshape(height,width,3)
        curr=rgb[:,:,1].astype(np.int16)
        l=float((.21*rgb[:,:,0].mean()+.72*curr.mean()+.07*rgb[:,:,2].mean()))
        if l<9 or rgb.max()<40:dark.append(idx)
        if previous is not None:
            v=float(np.abs(curr-previous).mean())
            diffs.append(v)
            if v<.008:
                z+=1;longest=max(longest,z)
                if z==5:freezes.append(idx-4)
            else:z=0
            if idx not in switches and abs(l-lums[-1])>32:flicker.append([idx,round(l-lums[-1],1)])
        previous=curr;lums.append(l);idx+=1
    assert not p.wait(),src
    assert idx==length(mode),idx
    keys=list(times);font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',17)
    for pg in range(math.ceil(len(keys)/12)):
        sub=keys[pg*12:pg*12+12]
        sheet=Image.new('RGB',(width*3,(height+26)*math.ceil(len(sub)/3)),(19,24,32))
        draw=ImageDraw.Draw(sheet)
        for k,it in enumerate(sub):
            x=k%3*width;y=k//3*(height+26)
            sheet.paste(samples[it],(x,y));draw.text((x+10,y+height+3),times[it],font=font,fill='#ffebcc')
        sheet.save(DEST/(label+'_%02d.jpg'%pg),quality=94,subsampling=0)
    peaks=np.argsort(np.asarray(diffs))[::-1]
    near=[(int(i)+1,round(diffs[i],3)) for i in peaks if i+1 not in switches][:12]
    return dict(frames=idx,luma_min_mean_max=[round(v,3) for v in [min(lums),np.mean(lums),max(lums)]],dark=dark,delta_min_median_max=[round(float(v),5) for v in [min(diffs),np.median(diffs),max(diffs)]],largest_in_shot=near,unchanged_max=longest,frozen=freezes,brightness_jumps=flicker)
def run(key):
    mode=key.split('_')[0]
    clean=key.endswith('_clean')
    f=D/(TITLES[mode]+('_无字幕' if clean else '')+'.mp4')
    begin=time.monotonic()
    report={'path':str(f),'size':f.stat().st_size,'technical':inspect(f)}
    print('VIDEO',key,report['technical'],flush=True)
    if not clean:report['text']=textcheck(mode)
    report['sound']=sound(f,mode)
    print('AUDIO',report['sound'],flush=True)
    report['visual']=visual=decoding(f,mode,key)
    with f.open('rb') as binary:report['sha256']=hashlib.file_digest(binary,'sha256').hexdigest()
    (DEST/(key+'.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print('MOTION',visual,flush=True)
    assert not visual['dark'] and not visual['frozen'] and not visual['brightness_jumps'],visual
    print('PASS',f.name,round(time.monotonic()-begin,2),'seconds',flush=True)
if __name__=='__main__':
    for i in sys.argv[1:] or ('parcel','short','full','full_clean'):run(i)

