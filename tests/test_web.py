import asyncio,json
from pathlib import Path
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    browser=await p.chromium.launch(headless=True, executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe')
    page=await browser.new_page(viewport={"width":1920,"height":1080})
    path=Path("web/index.html").resolve().as_uri()
    await page.goto(path)
    assert "圣诞庄园" in await page.title()
    await page.screenshot(path="tests/web-home-checked.png")
    await page.get_by_role("button",name="轻轻推开门，炉火还亮着").click()
    await page.wait_for_timeout(500)
    assert await page.locator("#hall").evaluate("(e)=>e.classList.contains('on')")
    for i in range(4):
      await page.locator(".gift").nth(i).click()
      await page.locator("#back").click()
    await page.locator(".gift").nth(4).click()
    assert await page.locator("#letter").evaluate("(e)=>e.classList.contains('on')")
    txt=await page.locator("#letterbody").inner_text()
    assert "祝你2027年，平安喜乐，万事胜意" in txt
    await page.screenshot(path="tests/web-letter-checked.png")
    print(json.dumps({"title":await page.title(),"paragraphs":await page.locator("#letterbody p").count(),"gifts":await page.locator(".gift").count(),"letter":True},ensure_ascii=False))
    await browser.close()
asyncio.run(main())
