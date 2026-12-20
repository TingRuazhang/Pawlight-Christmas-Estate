from pathlib import Path
import sys,json,time
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[2]
out=base/'tests/winter/walk'
out.mkdir(parents=True,exist_ok=True)
page=(base/'web/index.html').as_uri()
def run():
  with sync_playwright() as pp:
    errors=[]
    b=pp.chromium.launch(channel='chrome',headless=True,args=['--disable-background-timer-throttling','--disable-renderer-backgrounding'])
    p=b.new_page(viewport={'width':1920,'height':1080},offline=True)
    p.set_default_timeout(9000)
    p.on('console',lambda msg:errors.append(str(msg.text)[:180]) if msg.type in ['error','warning'] else None)
    p.on('requestfailed',lambda req:errors.append([req.url[:120],req.failure]) if req.failure!='net::ERR_ABORTED' else None)
    p.on('pageerror',lambda e: errors.append(str(e)))
    def snap(k,d=480):
      p.wait_for_timeout(d);p.screenshot(path=str(out/(k+'.jpg')),type='jpeg',quality=95)
      print(k,'ok',errors,flush=True)
    loc=p.locator
    def push(txt):
      loc('#roomPortal button:visible').filter(has_text=txt).last.click(timeout=5500)
    try:
      p.goto(sys.argv[1] if len(sys.argv)>1 else page)
      p.wait_for_timeout(360)
      assert not loc('#estateMap').is_visible()
      p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
      snap('hall',950);p.click('#estateMap');snap('map')
      p.click('#route-yard');snap('yard')
      for i in range(4):p.click('.tour-pin',timeout=8000)
      snap('snow',660)
      push('蓝');snap('blue')
      push('姜饼厨房');snap('kitchen')
      for i in range(3):p.click('.tour-pin')
      snap('baked')
      push('薄荷');snap('mint')
      push('星愿钟楼');snap('bells',880)
      push('录旋律')
      for j in ('1','4','7','5'):p.keyboard.press(j);p.wait_for_timeout(172)
      push('保存旋律');push('回放');snap('playing',307)
      p.wait_for_timeout(1290);push('跟奏')
      for j in '33333335123':p.keyboard.press(j);p.wait_for_timeout(95)
      push('圣诞邮车');snap('station')
      push('鸣笛发车');snap('train',1880)
      p.wait_for_timeout(11000 if loc('.tour-film').count() else 300)
      push('极光湖畔');snap('lake')
      push('自动连星');p.wait_for_timeout(2475);snap('stars')
      push('换一幅星图');push('自动连星');snap('heart',2980)
      push('地图');snap('completed')
      assert loc('.atlas-door.visited').count()==5
      for w in (1024,720,420):
        p.set_viewport_size(dict(width=w,height=round(w*9/16)))
        snap('map'+str(w),145)
      p.set_viewport_size(dict(width=896,height=504))
      p.click('#route-kitchen');snap('kitchenSmall',310)
      p.keyboard.press('Escape');snap('hallSmall')
      p.click('#restart');p.wait_for_timeout(410)
      assert not loc('#estateMap').is_visible()
      p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on');p.click('#estateMap')
      assert loc('.atlas-door.visited').count()==0
      p.keyboard.press('Escape');p.click('#room-yard-entry');p.wait_for_selector('.at-yard .tour-pin')
      p.click('.tour-pin');p.keyboard.press('Escape')
      p.click('#room-bells-entry');p.wait_for_timeout(1800)
      assert loc('.at-bells .bell-key').count()==8
      p.keyboard.press('Escape');assert loc('#estateMap').is_visible()
      print('Verified reset and cancellation. Browser errors:',errors)
      assert not errors
    except Exception:
      snap('error',100)
      print(p.evaluate('document.querySelector("#roomPortal").innerText'),errors,flush=True)
      raise
    finally:b.close()
if __name__=='__main__':run()


