"""Check the real photo track over the 3-D camera exposure by exposure."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,sys,math
base=Path(__file__).resolve().parents[2]
out=base/'tests/winter/arrival'
uri=next((x for x in sys.argv if x.startswith('file:')),(base/'web/index.html').as_uri())
pics=[base/f'assets/user/user_{i:02}.png' for i in [3,4,1,2,7,5,6,8]]
with sync_playwright() as pp:
    errors=[];blocked=[];points=[]
    b=pp.chromium.launch(channel='chrome',headless=True,args=['--disable-background-timer-throttling','--disable-renderer-backgrounding'])
    p=b.new_page(viewport=dict(width=1920,height=1080),offline=True)
    p.set_default_timeout(12000)
    p.on('console',lambda msg:errors.append(str(msg.text)[:240]) if msg.type in ['error','warning'] else None)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('requestfailed',lambda r: blocked.append([r.url,r.failure]) if r.failure!='net::ERR_ABORTED' else None)
    p.goto(uri)
    def snap(k):
        p.screenshot(type='jpeg',quality=96,path=str(out/('pictures_'+str(k)+'.jpg')))
    def measure(f):
        p.evaluate('''async f=>{
          cinematicVideo.pause();
          const done=new Promise(y=>cinematicVideo.addEventListener('seeked',y,{once:true}));
          cinematicVideo.currentTime=(f+.05)/60;await done;
        }''',f)
        p.wait_for_timeout(225)
        result=p.evaluate('''f=>{
          const rt=document.querySelector('#overlayLayer').getBoundingClientRect();
          let row=ESTATE_HANGERS.rows[f-ESTATE_HANGERS.first] || Array(8).fill(null),worst=0,n=0,stamp=[];
          for (let j=0;j<8;j++){
            const item=document.querySelector('#customSlot_'+j),style=getComputedStyle(item);
            const shown=style.visibility==='visible' && getComputedStyle(overlayLayer).opacity>0.95 && style.display!=='none';
            if(!row[j]){if(shown)stamp.push('unexpected '+j);continue}
            if(!shown){stamp.push('absent '+j);continue}
            n++;
            const m=new DOMMatrix(item.style.transform);
            const W=item.offsetWidth,H=item.offsetHeight;
            for (let [i,[x,y]] of [[0,0],[W,0],[W,H],[0,H]].entries()){
                const pt=new DOMPoint(x,y).matrixTransform(m);
                const e=Math.hypot((pt.x/pt.w)*1920/rt.width-row[j][2*i]/16,(pt.y/pt.w)*1080/rt.height-row[j][2*i+1]/16);
                worst=Math.max(worst,e);
            }
          }
          return {f,n,stamp,worst,t:cinematicVideo.currentTime};
        }''',f)
        points.append(result);print(result,flush=True)
        snap(f)
        assert not result['stamp'] and result['worst']<.15,result
    try:
        p.click('#photos')
        p.set_input_files('#memoryMany',[str(v) for v in pics])
        p.wait_for_function("() => document.querySelectorAll('.custom-photo-slot.active').length===8")
        p.click('#uploadClose');p.click('#enter')
        p.wait_for_function("() => cinematicVideo.currentTime>.04")
        p.evaluate('cinematicVideo.currentTime=11.15')
        p.wait_for_function("() => cinematicVideo.currentTime>11.30")
        for t in (690,703,713,730,741,765,790,815,835):measure(t)
        p.set_viewport_size(dict(width=1074,height=622))
        measure(818)
        p.click('#skipCine');p.wait_for_selector('#hall.on')
        assert p.locator('#overlayLayer.following, .show-back').count()==0
        assert p.locator('.custom-photo-slot.active:visible').count()==8
        snap('stable')
        p.click('#restart')
        p.set_viewport_size(dict(width=1920,height=1080))
        p.wait_for_timeout(710)
        assert p.evaluate("getComputedStyle(overlayLayer).opacity==='0'")
        p.click('#enter')
        p.wait_for_function("() => !cinematicVideo.paused")
        p.wait_for_selector('#hall.on',timeout=20000)
        quality=p.evaluate('''()=>{const v=cinematicVideo.getVideoPlaybackQuality();return [v.totalVideoFrames,v.droppedVideoFrames]}''')
        assert p.locator('#overlayLayer.following, .show-back').count()==0
        assert p.locator('.custom-photo-slot.active:visible').count()==8
        snap('final')
        print('Natural landing, including preceding seeks',quality,flush=True)
        assert not errors and not blocked,(errors,blocked)
    except Exception:
        snap('error');print('errors',errors,blocked);raise
    finally:
        (out/'personal.json').write_text(json.dumps(dict(samples=points,errors=errors,blocked=blocked),ensure_ascii=False,indent=2),encoding='utf8')
        b.close()
