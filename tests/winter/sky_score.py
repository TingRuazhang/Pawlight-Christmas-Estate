from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
import numpy as np
root=Path(__file__).resolve().parents[2]
dst=root/'tests/winter/lights'
with sync_playwright() as pp:
    browser=pp.chromium.launch(channel='chrome',headless=True)
    p=browser.new_page(viewport=dict(width=1920,height=1080))
    p.set_default_timeout(12000)
    errors=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('console',lambda msg:errors.append(str(msg.text)[:240]) if msg.type in ['error','warning'] else None)
    if 'draft' in sys.argv:p.add_init_script(path=str(dst/'draft-stock.js'))
    p.goto((root/'web/index.html').as_uri())
    p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
    p.click('#estateMap');p.click('#route-palace');p.wait_for_selector('#palaceShow')
    p.evaluate('''() => {const fun=EstateFlotilla.paint;EstateFlotilla.paint=(context,step)=>fun(context,window.jog??step)}''')
    for j in [8,14,20,35,39,44,52,55,61]:
        p.evaluate('i=>window.jog=i',j)
        p.wait_for_timeout(261);p.screenshot(path=str(dst/f'sky{j}.png'),clip=dict(x=288,y=0,width=1344,height=290))
    print(errors,flush=True)
    p.evaluate('()=>delete window.jog')
    p.click('#palaceShow');p.click('#palaceHide');p.wait_for_timeout(2493)
    print(p.evaluate('''async () => {
    const times=[],start=performance.now();let last=null;
    await new Promise(resolve=>{function tick(t){if(last!==null)times.push(t-last);last=t;
      if(t<start+4660)requestAnimationFrame(tick);else resolve();}
      requestAnimationFrame(tick);});
    times.sort((a,b)=>a-b);
    return {fps:1000*times.length/times.reduce((a,b)=>a+b),p95:times[Math.floor(times.length*.95)],max:times.at(-1),d:document.querySelector('.palace-canvas').dataset.mode};
    }'''),flush=True)
    browser.close();assert not errors,errors
