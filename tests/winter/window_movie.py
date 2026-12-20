"""Create a real movie through the offline UI. Check cancel/retry and the resulting file."""
from pathlib import Path
import json,sys,time,subprocess as sp,hashlib
import numpy as np
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw
from verify_films import sound
base=Path(__file__).resolve().parents[2];out=base/'tests/winter/frost';out.mkdir(exist_ok=True)
entry=next((k for k in sys.argv if k.startswith('file:')),(base/'web/index.html').as_uri())
film=out/'film.mp4'
def operate():
    trouble=[];queue=[];probes=[]
    with sync_playwright() as pp:
        browser=pp.chromium.launch(channel='msedge' if 'edge' in sys.argv else 'chrome',headless=True)
        ctx=browser.new_context(viewport={'width':1920,'height':1080},offline=True,accept_downloads=True)
        p=ctx.new_page();p.set_default_timeout(16000)
        p.on('pageerror',lambda e: trouble.append(str(e)))
        p.on('request',lambda r: trouble.append(r.url[:145]) if r.url.startswith(('http://','https://')) else None)
        def console(e):
            if e.type in ('error','warning','info'):
                print(e.type,e.text[:230],flush=True)
                if e.type=='error':trouble.append(e.text[:230])
        p.on('console',console)
        p.on('download',lambda dl:queue.append(dl))
        def snap(key):
            p.screenshot(path=str(out/(key+'.jpg')),type='jpeg',quality=96)
        p.goto(entry);p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        p.click('#windowSeat');p.wait_for_selector('#glassRoom:not([hidden])')
        p.click('#fogDesign');p.click('[data-trace=heart]')
        p.wait_for_function('fogPlay.getAttribute("aria-pressed")==="true"')
        p.click('#fogSave');p.wait_for_selector('#fogMovie:enabled');snap('export_options')
        p.click('#fogMovie');p.wait_for_selector('#fogStudio:visible')
        assert p.locator('#fogDedication').get_attribute('maxlength')=='28'
        p.fill('#fogDedication','不用赶路，今晚慢慢走。');snap('studio')
        p.click('#fogMake')
        p.wait_for_function('fogProgress.value>1||!fogMake.disabled',timeout=34000)
        assert p.locator('#fogMake').is_disabled(),p.locator('#fogTime').text_content()
        p.click('#fogCancel');p.wait_for_selector('#fogStudio',state='hidden')
        assert p.locator('#fogSave').is_enabled() and not queue
        p.click('#fogSave');p.click('#fogMovie')
        assert p.input_value('#fogDedication')=='不用赶路，今晚慢慢走。'
        p.fill('#fogDedication','愿你日有小暖，岁有小安，所遇皆善，所行皆顺。')
        start=time.monotonic();p.click('#fogMake')
        capture=False;done=0
        while not queue and time.monotonic()-start<176:
            p.wait_for_timeout(600)
            val,visible,enabled,txt=p.evaluate('[fogProgress.value,!fogStudio.hidden,!fogMake.disabled,fogTime.textContent]')
            if visible and enabled:raise AssertionError(txt)
            if val>96 and val<820 and not capture:
                snap('studio_export');capture=True
            if val>done+80 or val<done:
                done=val;probes.append([round(time.monotonic()-start,1),val]);print(probes[-1],txt,flush=True)
        assert len(queue)==1,probes
        download=queue[0]
        assert download.suggested_filename=='圣诞庄园_雾窗手笺.mp4' and not download.failure()
        download.save_as(film)
        p.wait_for_selector('#fogStudio',state='hidden');p.click('#fogExit');p.wait_for_selector('#glassRoom',state='hidden')
        assert not trouble,trouble
        browser.close()
        print('Saved',film,film.stat().st_size,round(time.monotonic()-start,2),flush=True)
    return probes
def verify(path):
    def ff(*cmd):return sp.check_output(['ffprobe','-v','error',*cmd,path])
    data=json.loads(ff('-show_entries','stream=codec_name,avg_frame_rate,r_frame_rate,width,height,nb_frames,duration,pix_fmt,color_space,color_transfer,color_primaries,sample_rate,channels,start_time,time_base,bit_rate','-of','json'))
    v,a=data['streams']
    print(data,flush=True)
    assert (v['codec_name'],a['codec_name'],v['width'],v['height'])==('h264','aac',1920,1080)
    # WebCodecs may preserve the canvas's full-range sRGB or emit limited-range AVC.
    assert v['pix_fmt'] in ('yuvj420p','yuv420p')
    assert v['avg_frame_rate']==v['r_frame_rate']=='60/1' and int(v['nb_frames'])==900
    assert a['channels']==2 and a['sample_rate']=='44100'
    assert all(abs(float(s['duration'])-15)<.02 and abs(float(s['start_time']))<.002 for s in (v,a))
    pts=ff('-select_streams','v','-show_entries','packet=pts','-of','csv=p=0')
    t=sorted(int(k.split(b',')[0]) for k in pts.splitlines() if k)
    assert t==[i*int(v['time_base'].split('/')[1])//60 for i in range(900)]
    picks=[0,56,145,250,375,430,440,478,562,650,790,860,899]
    w=480;h=270;sheet=Image.new('RGB',(3*w,5*(h+20)),(24,25,32));draw=ImageDraw.Draw(sheet)
    proc=sp.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-i',path,'-map','0:v:0','-an','-filter_threads','1','-vf',f'scale={w}:{h}:flags=area','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
    j=freeze=longest=0;prev=None;luma=[];diff=[]
    while raw:=proc.stdout.read(w*h*3):
        frame=np.frombuffer(raw,'u1').reshape((h,w,3));curr=frame[:,:,1].astype(np.int16)
        luma.append(round(float(frame.mean()),3))
        if prev is not None:
            v=float(abs(curr-prev).mean());diff.append(v)
            freeze=freeze+1 if v<.008 else 0
            longest=max(longest,freeze)
        prev=curr
        if j in picks:
            q=picks.index(j);x=q%3*w;y=q//3*(h+20)
            sheet.paste(Image.frombytes('RGB',(w,h),raw),(x,y));draw.text((x+10,y+h+3),'f'+str(j),fill='#fff0cc')
        j+=1
    assert not proc.wait() and j==900
    sheet.save(out/'movie_proof.jpg',quality=94,subsampling=0)
    data['motion']=dict(frames=j,min_brightness=min(luma),max_step=max(abs(float(y)) for y in np.diff(luma)),longest_hold=longest,median_delta=round(float(np.median(diff)),4))
    print(data['motion'])
    assert longest<5 and min(luma)>9 and data['motion']['max_step']<32
    data['sound']=sound(path,'window',duration_frames=900)
    print(data['sound'])
    data.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size)
    return data
if __name__=='__main__':
    stages=[] if 'verify' in sys.argv else operate()
    result=verify(film)
    result.update(progress=stages)
    (out/'movie.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS 15 seconds, 900 unique timestamps, offline export and music')
