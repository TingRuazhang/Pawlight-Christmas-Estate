"""Black-box, disconnected Chrome countdown. No animation clock or timers mocked."""
from pathlib import Path
import sys,json,time
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[2]
art=base/'tests/winter/countdown'
art.mkdir(exist_ok=True,parents=True)
link=next((k for k in sys.argv if k.startswith('file:')),(base/'web/index.html').as_uri())
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome',headless=True)
    ctx=b.new_context(viewport=dict(width=1920,height=1080),offline=True)
    p=ctx.new_page();p.set_default_timeout(9700)
    if 'interrupted' in sys.argv:
        # A separate, deliberately incomplete QA source. Its abrupt end
        # must not stop the real clock or leave a frozen picture on screen.
        path=json.dumps((art/'cutshort.mp4').as_uri())
        p.add_init_script('''document.addEventListener('DOMContentLoaded',()=>{
          WINTER_FILMS.push('chimes');
          const previous=EstateReel.attach;
          EstateReel.attach=(v,k)=>{
            if(k!=='chimes')return previous(v,k);
            const s=document.createElement('source');s.src='''+path+''';s.type='video/mp4';v.append(s);
          };
        })''')
    errors=[];web=[];fail=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('request',lambda r:web.append(r.url) if r.url.startswith('http') else None)
    p.on('requestfailed',lambda r:fail.append([r.url,r.failure]) if r.failure!='net::ERR_ABORTED' else None)
    p.on('console',lambda msg:errors.append(str(msg.text)[:260]) if msg.type in ('error','warning') else None)
    L=p.locator
    def snap(key,d=580):
        if d:p.wait_for_timeout(d)
        p.screenshot(type='jpeg',quality=97,path=str(art/(key+'.jpg')))
        print(key,p.evaluate('[frame.className,document.activeElement.id,secondsLeft.textContent]'),errors,flush=True)
    def enter():
        p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
    def formcheck(width):
        p.set_viewport_size(dict(width=width,height=round(width*9/16)))
        snap('ready'+str(width),700 if width==1920 else 210)
        assert not p.evaluate('''() => ["clockForm","clockWish","startClock","yearTitle","leaveClock"].filter(k=>{
            const b=document.getElementById(k),r=b.getBoundingClientRect();
            return r.x<0||r.y<0||r.right>innerWidth+1||r.bottom>innerHeight+1||b.clientWidth+2<b.scrollWidth
        })''')
    try:
        p.goto(link);p.wait_for_selector('#enter')
        assert not L('#carillon').is_visible()
        assert L('#overlayLayer').get_attribute('inert') is not None
        enter()
        p.click('#treeChime')
        assert L('#treeChime').get_attribute('aria-pressed')=='true'
        snap('star')
        p.click('#newYearClock');p.wait_for_selector('#clockWish')
        assert L('#treeChime').get_attribute('aria-pressed')=='false'
        p.mouse.move(17,11)
        for width in [1920,1280,790,420]:formcheck(width)
        p.fill('#clockWish','愿你每一次踏上回家的路都能看见有人提着灯在路口静静地等你')
        p.click('#startClock');snap('small',660)
        p.keyboard.press('Escape');assert not L('#carillon').is_visible()
        p.click('#newYearClock');p.wait_for_selector('#clockWish')
        assert p.input_value('#clockWish')==''
        p.click('#startClock');p.click('#skipClock')
        p.wait_for_selector('#wish.on');assert '平安喜乐' in L('#skyWishText').text_content()
        p.click('#wishclose');p.set_viewport_size(dict(width=1920,height=1080))
        p.click('#newYearClock');p.wait_for_selector('#clockWish')
        value='愿寄出的每一封信，都能等到回音。'
        p.fill('#clockWish',value)
        watching=p.evaluate('WINTER_FILMS.includes("chimes")')
        if watching:p.wait_for_function('clockFilm.readyState>=2')
        p.evaluate("""() => {
          window.steps=[];window.deltas=[];let last=0;
          new MutationObserver(()=>steps.push([secondsLeft.textContent,performance.now()])).observe(secondsLeft,{childList:true});
          function frame(t){
            if(last)deltas.push(t-last);last=t;
            if(!carillon.hidden)requestAnimationFrame(frame);
          }requestAnimationFrame(frame);
        }""")
        p.press('#clockWish','Enter')
        for n in [10,7,3,1,0]:
            p.wait_for_function('n=>secondsLeft.textContent===(n?String(n):"新年快乐")',arg=n,timeout=5000)
            if n==10 and watching:
                p.wait_for_function('clockFilm.currentTime>.095 && carillon.classList.contains("projecting")',timeout=2000)
            snap('number'+str(n),278)
            expected=bool(n and watching and (n==10 or 'interrupted' not in sys.argv))
            assert p.evaluate('carillon.classList.contains("projecting")')==expected,(n,expected)
        p.wait_for_selector('#wish.on');snap('wished',1930)
        data=p.evaluate('''() => ({steps,deltas,received:skyWishText.textContent,overlays:[frame.className,carillon.hidden,personalWish.value]})''')
        assert data['received']==value and data['overlays'][2]==value
        assert [x[0] for x in data['steps']]==[str(i) for i in range(10,0,-1)]+['新年快乐']
        dt=[v[1]-data['steps'][0][1] for v in data['steps']]
        assert all(abs(n*1000-t)<215 for n,t in enumerate(dt)),dt
        print('seconds',[round(v) for v in dt],'max error',max(abs(n*1000-t) for n,t in enumerate(dt)),flush=True)
        p.click('#wishclose');p.click('#newYearClock');p.wait_for_selector('#clockWish')
        assert p.input_value('#clockWish')==value
        p.click('#leaveClock')
        p.click('#room-bells-entry')
        p.get_by_role('button',name='录旋律',exact=True).click()
        for k in '357':p.keyboard.press(k);p.wait_for_timeout(145)
        p.get_by_role('button',name='保存旋律',exact=True).click()
        p.keyboard.press('Escape')
        p.click('#treeChime');assert '记住了' in L('#hint').text_content()
        p.click('#restart');p.wait_for_selector('#enter');assert L('#treeChime').get_attribute('aria-pressed')=='false'
        enter();p.click('#newYearClock');p.wait_for_selector('#clockWish')
        assert p.input_value('#clockWish')==''
        p.click('#leaveClock');p.click('#estateMap');p.wait_for_selector('#route-bells');p.keyboard.press('Escape')
        p.click('#wishbtn');p.wait_for_selector('#wish.on')
        assert '平安喜乐' in L('#skyWishText').text_content()
        assert not (errors or fail or web),(errors,fail,web)
        deltas=sorted(data.pop('deltas'))
        data['measuredHzWithSnapshots']=round(1000*len(deltas)/sum(deltas),2)
        data['p95']=round(deltas[int(.95*len(deltas))],2)
        print(data,flush=True)
        (art/('interrupted.json' if 'interrupted' in sys.argv else 'clock.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    except:
        snap('fault',55);print('errors',errors,web,fail);raise
    finally:
        b.close()

