"""Regression test for the first-person, free-roam estate entrance."""
import asyncio, json
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]

async def main():
    errors = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe')
        page = await browser.new_page(viewport={'width': 1920, 'height': 1080})
        page.on('pageerror', lambda e: errors.append(str(e)))
        await page.context.set_offline(True)
        await page.goto((ROOT / 'web/index.html').as_uri(), wait_until='load')
        await page.wait_for_timeout(650)
        await page.click('#exploreNow')
        await page.wait_for_selector('#hall.on')
        await page.wait_for_function('() => document.querySelector("#frame").classList.contains("first-person-mode")')
        await page.mouse.move(1550, 610)
        look = await page.locator('#frame').evaluate('(e) => [e.style.getPropertyValue("--fp-look-x"), e.style.getPropertyValue("--fp-look-y")]')
        assert any(look), look
        assert await page.locator('#stairsHotspot').count() == 1
        await page.click('#stairsHotspot')
        await page.wait_for_selector('#roomPortal.at-upstairs:not([hidden])')
        assert await page.locator('#fpLocation').text_content() == '二楼回忆画廊'
        await page.keyboard.press('Escape')
        await page.wait_for_timeout(250)
        await page.keyboard.press('e')
        await page.wait_for_selector('#roomPortal:not([hidden])')
        assert await page.locator('#roomPortal').evaluate('(e) => e.classList.contains("at-upstairs")')
        assert await page.locator('#roomPortal').evaluate('(e) => e.classList.contains("first-person-room")')
        assert await page.locator('#fpLocation').text_content() == '二楼回忆画廊'
        await page.keyboard.press('Escape')
        await page.wait_for_timeout(250)
        assert await page.locator('#hall.on').count() == 1
        await page.keyboard.press('m')
        await page.wait_for_selector('#roomPortal.is-map')
        assert await page.locator('#route-upstairs').count() == 1
        assert not errors, errors
        print(json.dumps({'first_person': True, 'pointer_look': look, 'upstairs': True, 'map_route': True, 'errors': errors}, ensure_ascii=False))
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
