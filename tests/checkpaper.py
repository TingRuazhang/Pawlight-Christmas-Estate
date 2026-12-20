import asyncio,json
from playwright.async_api import async_playwright
async def main():
 async with async_playwright() as p:
  b=await p.chromium.launch(headless=True,executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe')
  q=await b.new_page(viewport={'width':1920,'height':1080})
  await q.goto('file:///D:/Users/10984/Documents/ChatGPT/New%20project/Pawlight/web/index.html')
  await q.locator('#enter').click()
  for i in range(4):
   await q.locator('.gift').nth(i).click();await q.locator('#back').click()
  await q.locator('.gift').nth(4).click()
  print(await q.locator('.paper').evaluate("(e)=>({bg:getComputedStyle(e).backgroundColor,bgi:getComputedStyle(e).backgroundImage,op:getComputedStyle(e).opacity,letter:getComputedStyle(document.querySelector('#letter')).opacity})"))
  await q.screenshot(path='tests/web-letter-new.png')
  await b.close()
asyncio.run(main())
