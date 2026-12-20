"""Import original local pictures. Check the flat PNG print and the browser
against the exact eight locations on the actual 3-D tree, including 4:3 and
portrait images. This uses the events exposed by Chrome, not a local server.
"""
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat
import sys,json,re,cv2 as cv
base=Path(__file__).resolve().parents[2]
out=base/'tests/winter/walk';out.mkdir(exist_ok=True,parents=True)
uri=next((x for x in sys.argv if x.startswith('file:')),(base/'web/index.html').as_uri())
pics=[base/f'assets/user/user_{i:02}.png' for i in [5,7,6,8,2,1,4,3]]
sample='你留给我的那个冬夜'
note='一起去山里等初雪。你把手套分给我一只，另外两只手就在口袋里牵着。'
def pixel(x):
    with Image.open(x) as im:return np.asarray(im.convert('RGB'))
def check(path1,path2):
    a=pixel(path1);b=pixel(path2)
    assert a.shape==b.shape==(1080,1920,3)
    raw=(base/'web/index.html').read_text(encoding="utf-8-sig")
    quads=json.loads(re.search(r'pics:\s*(\[[^;]+?\])\s*,\s*gifts:',raw).group(1))
    score=[]
    for q in quads:
        pts=np.array(q,np.float32)
        h=cv.getPerspectiveTransform(pts,np.float32([[0,0],[143,0],[143,143],[0,143]]))
        def canon(m):
            f=cv.warpPerspective(m,h,(144,144))[5:-5,5:-5]
            return cv.GaussianBlur(cv.cvtColor(f,cv.COLOR_RGB2GRAY),(7,7),2)
        aa,bb=canon(a),canon(b)
        score.append(float(np.corrcoef(aa.ravel(),bb.ravel())[0,1]))
    print('All photo regions',np.round(score,4),flush=True)
    assert min(score)>.932,score
    return score
with sync_playwright() as pp:
    errors=[];blocked=[]
    b=pp.chromium.launch(channel='chrome',headless=True)
    p=b.new_page(viewport=dict(width=1920,height=1080),accept_downloads=True,offline=True)
    p.set_default_timeout(11000)
    p.on('console',lambda msg:errors.append(str(msg.text)[:240]) if msg.type in ['error','warning'] else None)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('request',lambda r: blocked.append(r.url[:145]) if r.url.startswith(('http:','https:')) else None)
    p.goto(uri)
    def snap(k,d=330):
        p.wait_for_timeout(d);p.screenshot(path=str(out/('tree_'+k+'.jpg')),type='jpeg',quality=97)
        print(k,errors,flush=True)
    def save(name):
        p.wait_for_selector('#saveTree:enabled')
        with p.expect_download(timeout=16800) as grab:p.click('#saveTree')
        target=out/('tree_'+name+'.png');grab.value.save_as(target)
        with Image.open(target) as im:
            assert im.size==(1920,1080) and sum(ImageStat.Stat(im.convert('L')).mean)>35
        print(name,'downloaded',target.stat().st_size,flush=True)
        return target
    try:
        p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        p.click('#photos');snap('new');assert p.locator('#uploadList button:visible').count()==8
        p.set_input_files('#memoryMany',[str(f) for f in pics]);p.wait_for_selector('#saveTree:enabled')
        assert p.locator('.custom-photo-slot.active').count()==8
        ratios=p.evaluate('()=>[...document.querySelectorAll(".custom-photo-slot.active img")].map(i=>i.naturalWidth/i.naturalHeight)')
        print('matched aspect ratios',ratios,flush=True)
        assert min(ratios[:4])>1.17 and max(ratios[4:7])<.9
        p.click('[data-select="0"]')
        p.fill('#memoryName',sample);p.fill('#memoryNote',note)
        snap('batch');p.drag_and_drop('[data-select="0"]','[data-select="2"]')
        assert p.locator('#memoryName').input_value()==sample
        p.drag_and_drop('[data-select="2"]','[data-select="0"]')
        p.keyboard.press('Escape')
        if p.locator('#upload').is_visible():p.click('#uploadClose')
        p.wait_for_timeout(680);p.screenshot(path=str(out/'tree_cropped.png'))
        p.locator('.frame-hotspot').nth(0).click();snap('album')
        assert p.locator('#viewerTitle').text_content()==sample and p.locator('#picNote').text_content()==note
        assert p.locator('#albumPlay').get_attribute('data-local')=='yes'
        p.click('#albumPlay');p.wait_for_selector('#photoViewer.local-roll')
        p.keyboard.press('Escape');p.keyboard.press('Escape');p.click('#photos')
        user=save('print')
        scores=check(user,out/'tree_cropped.png')
        p.click('#mode4');assert p.locator('.custom-photo-slot.active').count()==4
        snap('four')
        p.click('#mode8');assert p.locator('.custom-photo-slot.active').count()==8
        p.click('#uploadClose');p.click('#boxHotspot_0');p.wait_for_timeout(565);p.click('#back');p.wait_for_timeout(950);p.click('#photos')
        bear=save('teddy');a=pixel(user);z=pixel(bear)
        assert np.mean(np.abs(a[682:948,104:362].astype(float)-z[682:948,104:362]))>10
        assert np.array_equal(a[280:762,680:1246],z[280:762,680:1246])
        p.set_input_files('input[data-slot="1"]',dict(name='test.png',mimeType='image/png',buffer=b'not an image'))
        p.wait_for_selector('#saveTree:enabled');assert p.locator('.custom-photo-slot.active').count()==8
        assert '没有读到' in p.inner_text('#memoryStatus')
        p.click('#memoryUndo')
        assert p.locator('.custom-photo-slot.active').count()==7
        p.set_input_files('input[data-slot="0"]',str(pics[0]))
        p.wait_for_selector('#saveTree:enabled')
        for w in [1180,800,670,420]:
            p.set_viewport_size(dict(width=w,height=round(w*9/16)))
            snap(str(w));g=p.evaluate('()=>[upload.scrollWidth-upload.clientWidth,upload.scrollHeight-upload.clientHeight]')
            print('size',w,g,flush=True);assert max(g)<3
        p.click('#resetPhotos');assert not p.locator('.custom-photo-slot.active').count()
        p.click('#uploadClose');p.set_viewport_size(dict(width=1920,height=1080))
        p.click('#restart');p.wait_for_selector('#enter');p.click('#photos');snap('cover')
        p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        assert not p.locator('#upload.on').count()
        assert not errors and not blocked,(errors,blocked)
        (out/'measured_tree.json').write_text(json.dumps({'at':uri,'scores':scores,'external':blocked,'errors':errors}),encoding='utf8')
    except Exception:
        snap('mistake');raise
    finally:b.close()
