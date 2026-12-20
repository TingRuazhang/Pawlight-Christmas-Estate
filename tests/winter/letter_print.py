from pathlib import Path
from playwright.sync_api import sync_playwright
import re,sys
base=Path(__file__).resolve().parents[2]
dest=base/'tests/winter/walk'
expected=[a.strip('*') for a in (base/'assets/wishes.md').read_text(encoding='utf-8-sig').strip().split('\n\n')]
def run():
  with sync_playwright() as pp:
    errors=[]
    b=pp.chromium.launch(channel='chrome',headless=True)
    p=b.new_page(viewport=dict(width=1920,height=1080),device_scale_factor=2 if 'save' in sys.argv else 1)
    p.on('console',lambda msg:errors.append(str(msg.text)[:240]) if msg.type in ['error','warning'] else None)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.goto((base/'web/index.html').as_uri())
    p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
    p.click('#boxHotspot_4');p.click('#openLetterFromGift');p.wait_for_selector('#letter.on')
    p.evaluate('document.fonts.ready');p.wait_for_timeout(930)
    assert p.locator('#letterbody p').all_text_contents()==expected
    assert p.locator('#letterBig p').all_text_contents()==expected
    def measure():
      report=p.evaluate('''() => Object.fromEntries(['.postal-view','.folio-head','#letterLeft','#letterRight','.letter-signature','#letterbody','.stamp-red','.page-sprig'].map(s=>{let b=document.querySelector(s).getBoundingClientRect();return [s,[b.x,b.y,b.width,b.bottom].map(Math.round)]}))''')
      print('Text and art:',report)
    measure()
    if 'save' in sys.argv:
      p.add_style_tag(content='#frame #letter{background:radial-gradient(ellipse at 38% 30%,#2d4d4a,#081d27 75%)!important}#frame .mail-buttons{display:none!important}#frame #letter .paper-shell{top:6.32%;bottom:6.33%}#fxBurst{display:none}')
      p.wait_for_timeout(700)
      p.screenshot(path=str(base/'web/winter/art/letter2027.png'))
      from base64 import b64encode
      data=b64encode((base/'web/winter/art/letter2027.png').read_bytes()).decode('ascii')
      (base/'web/winter/letterfile.js').write_text('window.LETTER_FILE="'+data+'";\n',encoding='utf8')
    else:
      p.screenshot(path=str(dest/'letter.png'));p.click('#letterReader');p.wait_for_timeout(250);p.screenshot(path=str(dest/'reading.png'))
      p.locator('#readingPane').evaluate('(x)=>x.scrollTop=x.scrollHeight');p.wait_for_timeout(170);p.screenshot(path=str(dest/'reading_end.png'))
      p.click('#letterReader')
      for w in [1536,1366,1024,840]:
        p.set_viewport_size(dict(width=w,height=round(w*9/16)))
        p.wait_for_timeout(135);measure()
      p.screenshot(path=str(dest/'folioSmall.png'))
    print('contents match 19 paragraphs',len(expected),'errors',errors)
    assert not errors
    b.close()
if __name__=='__main__':run()

