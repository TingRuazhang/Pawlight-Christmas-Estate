"""Produce a local tree print from the actual viewer state with all presents
opened and the user's unedited set of photographs. No captions or buttons."""
from pathlib import Path
from PIL import Image,ImageStat
from playwright.sync_api import sync_playwright
import sys,hashlib,zipfile
P=Path(__file__).resolve().parents[2];QA=P/'tests/winter'
url=next((k for k in sys.argv if k.startswith('file:')),(P/'web/index.html').as_uri())
errors=[]
with sync_playwright() as pp:
    b=pp.chromium.launch(channel='chrome',headless=True)
    p=b.new_page(viewport=dict(width=1920,height=1080),offline=True,accept_downloads=True)
    p.set_default_timeout(11500)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('console',lambda msg:errors.append(str(msg.text)[:240]) if msg.type in ['error','warning'] else None)
    p.goto(url);p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
    for j in range(5):
        p.click(f'#boxHotspot_{j}');p.wait_for_timeout(725)
        if j==4:
            p.click('#openLetterFromGift');p.wait_for_selector('#letter.on');p.click('#letterclose')
        else:p.click('#back')
        p.wait_for_selector('#placedHotspot_'+str(j),state='visible')
    assert p.locator('.frame-hotspot').count()==8
    p.click('#photos')
    assert p.locator('.custom-photo-slot.active').count()==0
    with p.expect_download(timeout=18500) as ev:p.click('#saveTree')
    output=QA/'walk/hall_final.png'
    ev.value.save_as(output)
    with Image.open(output) as im:
        assert im.size==(1920,1080)
        assert ImageStat.Stat(im.convert('L')).mean[0]>25
    print(output,output.stat().st_size,hashlib.sha256(output.read_bytes()).hexdigest())
    assert not errors,errors
    if 'zip' in sys.argv:
        probe=QA/'screening'/'zip.html'
        probe.write_text('<a href="probe.zip" download>Archive</a>',encoding='utf8')
        with zipfile.ZipFile(probe.with_name('probe.zip'),'w')as z:z.writestr('hello.txt','offline')
        p.goto(probe.as_uri())
        try:
            with p.expect_download(timeout=2800)as ev:p.click('a')
            print('zip saved',ev.value.suggested_filename)
        except Exception as e:print('ZIP:',type(e),p.url)
    if 'publish' in sys.argv:
        (P/'dist/纪念图/回忆树.png').write_bytes(output.read_bytes())
    b.close()
