"""Visual QC of each actual browser track, including its original color.

Scale the moving image *after* decoding. Compare the first, last and
several intermediate samples with the actual 60 fps render negative.
Final release imports scan() and assesses the copies unpacked from ZIP.
"""
from pathlib import Path
import subprocess as sp,numpy as np,sys,json,math,cv2 as cv
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'src'))
from web_media import SHOTS,DIRECT
W=P/'render/winter';Q=P/'tests/winter'
def scan(path,clip):
    master=(W if clip in DIRECT else W/'extra')/clip
    width,height=320,180;chunk=width*height*3
    count=SHOTS[clip];targets={0,count//4,count//2,3*count//4,count-1}
    cuts={210,310,450} if clip=='arrival' else set()
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','2','-i',path,'-map','0:v:0','-an',
         '-filter_threads','1','-vf',f'scale={width}:{height}:flags=area:in_color_matrix=bt709,format=bgr24',
         '-fps_mode','passthrough','-pix_fmt','bgr24','-f','rawvideo','pipe:1']
    p=sp.Popen(cmd,stdout=sp.PIPE,bufsize=chunk*5)
    previous=first=None;old=None;bright=[];maxhold=hold=0;bad=[];delta=[];roi=[];peak=0;worst=0;steps=[]
    try:
        for i in range(count):
            frame=p.stdout.read(chunk)
            assert len(frame)==chunk,(clip,i,len(frame))
            rgb=np.frombuffer(frame,dtype=np.uint8).reshape(height,width,3)
            luma=cv.cvtColor(rgb,cv.COLOR_BGR2GRAY)
            light=float(np.mean(luma))
            bright.append(light)
            if light<6 or int(np.max(luma))<32:bad.append(i)
            if previous is not None:
                d=cv.mean(cv.absdiff(luma,previous))[0]
                delta.append(d)
                hold=hold+1 if previous_raw==frame else 0
                maxhold=max(hold,maxhold)
                if i not in cuts:
                    if d>peak:peak=d;worst=i
                    if abs(light-old)>22:steps.append([i,round(light-old,2)])
            else:first=luma
            previous=luma;previous_raw=frame;old=light
            if i in targets:
                original=cv.imdecode(np.fromfile(master/f'{i:04d}.png',dtype='uint8'),cv.IMREAD_COLOR)
                reference=cv.resize(original,(width,height),interpolation=cv.INTER_AREA)
                bias=float(np.abs(rgb.mean(axis=(0,1))-reference.mean(axis=(0,1))).max())
                roi.append([i,round(cv.PSNR(rgb,reference),2),round(bias,2)])
        assert not p.stdout.read(1),(clip,'extra frames')
    finally:
        p.stdout.close();code=p.wait()
    assert not code,(path,code)
    data={'frames':count,'mean_luma':[round(min(bright),2),round(max(bright),2)],'dark':bad,
        'frames_held':maxhold,'largest_motion':[worst,round(peak,3)],'jumps':steps,
        'mean_movement':round(float(np.mean(delta)),4),
        'end_start_diff':round(cv.mean(cv.absdiff(first,previous))[0],3),
        'sample_frame_psnr_bias':roi}
    return data
def issues(info):
    failed=[]
    if info['dark']:failed.append('black')
    if info['frames_held']>=9:failed.append('hold')
    if info['jumps']:failed.append('luminance')
    if max(item[2] for item in info['sample_frame_psnr_bias'])>6 or min(item[1] for item in info['sample_frame_psnr_bias'])<27:
        failed.append('reference')
    return failed
if __name__=='__main__':
    data={};problems={}
    for k in (sys.argv[1:] or SHOTS):
        for ext in ('mp4','webm'):
            name=k+'.'+ext;path=P/'web/winter'/name
            if not path.is_file():continue
            info=scan(path,k)
            data[name]=info
            print(name,info['frames'],'hold',info['frames_held'],'peak',info['largest_motion'],
                  'PSNR min',min(p[1] for p in info['sample_frame_psnr_bias']),'mean',info['mean_movement'],
                  'loop',info['end_start_diff'],'review',issues(info),flush=True)
            if issues(info):problems[name]=issues(info)
            (Q/'media_draft.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    assert not problems,problems

