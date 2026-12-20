"""Make a true local book, pull each leaf across the spine, and reopen
the file produced by the download button in a new, offline browser."""
from pathlib import Path
import json,sys,hashlib,time,re
from playwright.sync_api import sync_playwright
from PIL import Image,ImageChops,ImageStat
base=Path(__file__).resolve().parents[2]
out=base/'tests/winter/book';out.mkdir(exist_ok=True,parents=True)
uri=next((x for x in sys.argv if x.startswith('file:')),(base/'web/index.html').as_uri())
custom='personal' in sys.argv
software='software' in sys.argv
publish='publish' in sys.argv
prefix=('own_' if custom else 'book_')+('flat_' if software else '')
errors=[];blocked=[]
def fallbackcheck(a,b):
    def gray(f):
        with Image.open(f) as im:return im.convert('L').crop((300,190,1600,855))
    x=gray(a);y=gray(b)
    print('exposure and art',ImageStat.Stat(x).mean[0],ImageStat.Stat(x).stddev[0],'mean pixel difference',ImageStat.Stat(ImageChops.difference(x,y)).mean[0])
    assert ImageStat.Stat(x).stddev[0]>35
    assert ImageStat.Stat(ImageChops.difference(x,y)).mean[0]<10
def boot(b,uri):
    p=b.new_page(viewport=dict(width=1920,height=1080),offline=True,accept_downloads=True)
    p.on('console',lambda msg:errors.append(str(msg.text)[:240]) if msg.type in ['error','warning'] else None)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('requestfailed',lambda r: blocked.append([r.url[:135],r.failure]) if r.failure!='net::ERR_ABORTED' else None)
    p.on('request',lambda r:blocked.append(r.url[:145]) if r.url.startswith(('http:','https:')) else None)
    p.set_default_timeout(12000)
    p.goto(uri)
    return p
with sync_playwright() as pp:
    def fresh(disable):
        return pp.chromium.launch(channel='chrome',headless=True,args=(['--disable-webgl'] if disable else [])+['--disable-renderer-backgrounding'])
    b=fresh(software)
    p=boot(b,uri)
    def snap(k,d=250):
        if d:p.wait_for_timeout(d)
        p.screenshot(path=str(out/(prefix+k+'.jpg')),type='jpeg',quality=96)
    def wait(n,host='#bookDesk'):
        p.wait_for_selector(host+'[data-spread="'+str(n)+'"]')
        p.wait_for_timeout(120)
    def save(ctl,k):
        with p.expect_download(timeout=34000) as ev:p.click('#'+ctl)
        file=ev.value
        target=out/(prefix+k+Path(file.suggested_filename).suffix)
        file.save_as(str(target));print(k,file.suggested_filename,target.stat().st_size,flush=True)
        return target
    try:
        p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        if custom:
            p.click('#photos')
            p.set_input_files('#memoryMany',[str(base/f'assets/user/user_{i:02}.png') for i in [3,4,1,2,7,5,6,8]])
            p.wait_for_function("() => document.querySelectorAll('.custom-photo-slot.active').length===8")
            p.click('[data-select="0"]')
            p.fill('#memoryName','最想回到的那个冬夜')
            p.fill('#memoryNote','一起去山里等初雪。你把手套分给我一只，另外两只手就在口袋里牵着。')
            p.click('[data-select="1"]')
            p.fill('#memoryName','那一晚，漫天都是星星')
            p.fill('#memoryNote',r'</script><div>🕊️✨&“”')
            p.click('#uploadClose')
        p.locator('.frame-hotspot').nth(0).click();snap('panel',450)
        p.click('#turnByHand');wait(0)
        mode=p.get_attribute('#bookDesk','data-mode');print(mode,errors,blocked,flush=True)
        snap('start',390)
        assert mode==('paper' if software else 'spatial'),(mode,errors)
        p.mouse.move(1608,704);p.mouse.down()
        for i,x in enumerate([1411,1160,987,803,574]):
            p.mouse.move(x,679-i*31,steps=6);snap(f'pull{i}',120)
        p.mouse.up();wait(1);snap('pair2',85)
        p.mouse.move(600,485);p.mouse.down();p.mouse.move(720,499,steps=9);p.wait_for_timeout(428);p.mouse.up()
        p.wait_for_timeout(1310);assert p.locator('#bookDesk[data-spread="1"]').count()==1
        p.keyboard.press('ArrowRight');wait(2);snap('pair3')
        p.click('#paperRight');wait(3);snap('pair4')
        p.click('#paperLeft');wait(2);p.keyboard.press('Home');wait(0)
        x=save('saveSpread','original')
        p.set_viewport_size(dict(width=768,height=432));snap('tablet')
        p.set_viewport_size(dict(width=450,height=310));snap('mobile')
        p.set_viewport_size(dict(width=1920,height=1080))
        file=save('keepBook','album')
        p.keyboard.press('Escape');p.wait_for_selector('#bookDesk',state='detached')
        assert p.is_visible('#turnByHand')
        p.click('#turnByHand');p.keyboard.press('Escape');p.wait_for_timeout(850)
        assert p.locator('#bookDesk').count()==0
        p.keyboard.press('Escape');p.wait_for_selector('#photoViewer.on',state='hidden')
        p.click('#boxHotspot_1');p.click('#back')
        p.close();b.close()
        contents=file.read_text(encoding='utf8')
        assert not any(z in contents for z in ['file:///','blob:file','../raw/','<div>🕊','/user_','src="./winter'])
        b=fresh(software);p=boot(b,file.as_uri())
        wait(0,'#reader');snap('standalone',860)
        y=save('saveSpread','reopened')
        fallbackcheck(x,y)
        p.click('#autoBook');wait(1,'#reader')
        p.click('#autoBook');p.keyboard.press('End');wait(3,'#reader')
        snap('last')
        assert not errors and not blocked,(errors,blocked)
        if publish:
            assert not custom and not software
            import shutil
            dst=base/'dist/一册冬天·八张回忆.html'
            shutil.copyfile(file,dst)
            print('published',dst,hashlib.sha256(dst.read_bytes()).hexdigest())
        print('ok',prefix)
    except Exception:
        print('errors',errors,blocked,flush=True)
        if not p.is_closed():snap('error')
        raise
    finally:
        if b.is_connected():b.close()
