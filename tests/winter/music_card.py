from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat
import sys,time,json
P=Path(__file__).resolve().parents[2];out=P/'tests/winter/walk'
uri=next((k for k in sys.argv if k.startswith('file:')),(P/'web/index.html').as_uri())
with sync_playwright() as pp:
    errors=[];paths=[]
    b=pp.chromium.launch(channel='chrome',headless=True)
    ctx=b.new_context(viewport=dict(width=1920,height=1080),accept_downloads=True,offline=True)
    ctx.on('page',lambda p:p.set_default_timeout(10000))
    def connect(p):
        p.set_default_timeout(10000)
        p.on('pageerror',lambda e: errors.append(str(e)))
        p.on('console',lambda e:errors.append(str(e.text)[:240]) if e.type in ('error','warning') else None)
        p.on('requestfailed',lambda r:paths.append((r.url,r.failure)) if r.failure!='net::ERR_ABORTED' else None)
        p.on('request',lambda r:paths.append((r.url[:100],'external')) if not r.url.startswith(('file:','data:','blob:')) else None)
    p=ctx.new_page();connect(p)
    def snap(k,d=460,page=p):
        page.wait_for_timeout(d);page.screenshot(path=str(out/(k+'.jpg')),type='jpeg',quality=95)
        print(k,errors,flush=True)
    def button(s):return p.get_by_role('button',name=s,exact=True)
    def save(name):
        with p.expect_download() as save:p.click('#glassMail')
        dest=out/(name+'.html');save.value.save_as(dest)
        assert 800000<dest.stat().st_size<1900000
        data=dest.read_text(encoding='utf-8')
        assert 'file:' not in data and '.m4a' not in data and '../' not in data and 'Pawlight\\' not in data
        return dest
    def openfile(dest,name,message,n,write=False):
        single=ctx.new_page();connect(single)
        single.add_init_script('''{
          window.dings=[]; const create=AudioContext.prototype.createOscillator;
          AudioContext.prototype.createOscillator=function(){const t=create.call(this);dings.push(t);return t};
        }''')
        single.goto(dest.as_uri())
        assert single.evaluate('document.images.length===2&&Array.from(document.images).every(k=>k.complete&&k.naturalWidth===1920)')
        assert single.locator('img').last.get_attribute('alt')==message
        assert single.locator('script').count()==1
        snap(name+'_pristine',680,single)
        assert single.evaluate("""() => {
            const c=document.getElementById('drift'),g=c.getContext('2d');
            if(c.width!==1920||c.height!==1080||getComputedStyle(c).visibility!=='visible'||g.getContextAttributes().alpha)return false;
            const image=g.getImageData(684,478,556,206).data;
            let dark=0,light=0;
            for(let i=0;i<image.length;i+=4){if(image[i]+image[i+1]+image[i+2]<22)dark++;if(image[i]>150)light++}
            return dark<7000&&light>11000;
        }""")
        single.click('#play');single.wait_for_selector('#bells button')
        snap(name+'_playing',520,single)
        assert single.evaluate('dings.length>0')
        single.wait_for_selector('#play[aria-pressed="false"]',timeout=13400)
        assert single.evaluate('dings.length')==8*n
        single.keyboard.press('1');single.click('#bells button:nth-child(4)')
        assert single.evaluate('dings.length')==8*(n+2)
        single.set_viewport_size(dict(width=768,height=432))
        snap(name+'_mini',332,single)
        single.close()
        if write and 'publish' in sys.argv:
            import shutil
            shutil.copyfile(dest,P/'dist/送你一场雪·音乐贺卡.html')
        print('independent HTML',name,dest.stat().st_size,n,'notes',flush=True)
    try:
        p.goto(uri);p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        p.click('#estateMap');p.click('#mapGlobe');p.wait_for_selector('#snowglobe')
        if p.locator('#glassSkip').is_visible():p.click('#glassSkip')
        p.wait_for_selector('#snowglobe.settled');snap('keepsake_buttons',1830)
        first=save('music_card_2027')
        p.keyboard.press('Escape');p.click('#route-bells');button('录旋律').click()
        for i in [3,5,7,8,2,4,1]:
            p.keyboard.press(str(i));p.wait_for_timeout(179)
        button('保存旋律').click();snap('composer')
        p.set_viewport_size(dict(width=768,height=432));snap('composer_mini')
        p.click('#composeCard');p.wait_for_selector('#snowglobe.settled');snap('composer_target',1527)
        p.click('#glassWrite')
        msg='愿你抬头时，刚好有星星。'
        p.fill('#snowglobe input',msg);p.press('#snowglobe input','Enter');snap('compose_ready',476)
        second=save('music_written')
        p.click('#glassWrite');p.fill('#snowglobe input','</script><img src="local">');p.press('#snowglobe input','Enter')
        last=save('music_literal');assert '</script><img' not in last.read_text(encoding='utf8')
        p.keyboard.press('Escape');p.wait_for_selector('#composeCard');p.keyboard.press('Escape')
        p.wait_for_selector('#estateMap')
        openfile(second,'own',msg,7)
        openfile(first,'gift','愿你我皆是这人间的幸运儿。',20,True)
        assert not errors,errors
        assert not paths,paths
        print('PASS')
    except Exception:
        snap('music_error');print(paths);raise
    finally:b.close()

