"""圣诞庄园离线互动网页全流程 Chrome 自动化验收脚本。

通过真实无头 Chrome 直接以 file:// 方式双击打开 web/index.html，验证：
1. 封面明亮呈现、无黑屏、无 JS 控制台报错或未捕获异常；
2. 点击「轻轻推开门，炉火还亮着」后进入连续运镜（画面随帧推进）；
3. 进入大厅后五份礼物按钮与热点正常出现、壁炉炉火可显示；
4. 依次拆开五份礼物（包含小熊特写、热可可蒸汽、水晶球、木马八音盒、信封）；
5. 拆开红围巾小熊后状态切为持续坐到壁炉旁；
6. 新年信件 19 段原文逐字完整、无多余 markdown 星号、桌面双页无溢出；
7. 许愿烟花界面正常打开、输入 2027 愿望并触发烟花高潮与结尾祝福；
8. 重播按钮完整清理状态回到封面；
9. 全程保存关键节点高清截图到 tests/winter/full/ 目录供肉眼复核。
"""
import asyncio
import json
import sys
from io import BytesIO
from PIL import Image, ImageStat
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"
OUT = ROOT / "tests" / "winter" / "full"
OUT.mkdir(exist_ok=True, parents=True)


async def main() -> None:
    """执行完整网页交互验证并打印结构化验收报告。"""
    console_errors: list[str] = []
    page_errors: list[str] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, executable_path=CHROME)
        page = await browser.new_page(viewport={"width": 1920, "height": 1080})
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        uri = sys.argv[1] if len(sys.argv)>1 else (ROOT / "web" / "index.html").resolve().as_uri()
        await page.context.set_offline(True)
        page.set_default_timeout(12000)
        await page.goto(uri, wait_until="load")
        await page.wait_for_timeout(700)

        # 1. 量实际显示的封面，可涵盖视频、背景、画布及合成层。
        cover = await page.screenshot(path=str(OUT / "verify_01_cover.png"))
        cover_luma = round(ImageStat.Stat(Image.open(BytesIO(cover)).convert('L')).mean[0], 2)

        # 2. 点击推门，确认进入连续运镜状态并截图验证运镜推进
        await page.locator("#enter").click()
        await page.wait_for_timeout(1200)
        in_cinematic = await page.locator("#frame").evaluate("(e) => e.classList.contains('cinematic-mode')")
        await page.wait_for_function("() => cinematicVideo.currentTime > .015")
        cine_time_1 = await page.locator("#cinematicVideo").evaluate("(e) => e.currentTime")
        await page.wait_for_timeout(1200)
        cine_time_2 = await page.locator("#cinematicVideo").evaluate("(e) => e.currentTime")
        await page.screenshot(path=str(OUT / "verify_02_cinematic.png"))

        # 3. 跳过剩余运镜快速停稳进大厅，截图验证大厅与五份礼物按钮
        await page.locator("#skipCine").click()
        await page.wait_for_timeout(800)
        in_hall = await page.locator("#hall").evaluate("(e) => e.classList.contains('on')")
        gift_count = await page.locator("#giftbar .gift").count()
        await page.screenshot(path=str(OUT / "verify_03_hall_initial.png"))

        # 4. 依次打开前四份礼物（等待 2.8s 截取全屏无弹窗特效与小熊探头画面）
        await page.locator("#giftbar .gift").nth(0).click()
        await page.wait_for_timeout(2800)
        await page.screenshot(path=str(OUT / "verify_04_gift0_bear.png"))
        await page.locator("#back").click()
        await page.wait_for_timeout(800)
        await page.screenshot(path=str(OUT / "verify_05_hall_bear_seated.png"))

        for idx in (1, 2, 3):
            await page.locator("#giftbar .gift").nth(idx).click()
            await page.wait_for_timeout(2400 if idx == 1 else 700)
            if idx == 1:
                await page.screenshot(path=str(OUT / "verify_06_gift1_cocoa.png"))
            await page.locator("#back").click()
            await page.wait_for_timeout(300)

        # 5. 打开第五份礼物（信封动画 -> 自动或手动展开完整新年信）
        await page.locator("#giftbar .gift").nth(4).click()
        await page.wait_for_timeout(400)
        await page.screenshot(path=str(OUT / "verify_07_gift4_envelope.png"))
        already_open = await page.locator("#letter").evaluate("(e) => e.classList.contains('on')")
        if not already_open:
            await page.wait_for_timeout(1200)
            already_open = await page.locator("#letter").evaluate("(e) => e.classList.contains('on')")
        if not already_open:
            await page.locator("#openLetterFromGift").click()
            await page.wait_for_timeout(700)

        letter_on = await page.locator("#letter").evaluate("(e) => e.classList.contains('on')")
        p_count = await page.locator("#letterbody p").count()
        paragraphs = await page.locator("#letterbody p").all_text_contents()
        letter_txt = ''.join(paragraphs)
        expected = [s.strip().strip('*') for s in (ROOT / 'assets' / 'wishes.md').read_text(encoding="utf-8-sig").splitlines() if s.strip()]
        await page.evaluate('document.fonts.ready')
        # 验证对开双页信纸完全无溢出、零滚动条
        no_letter_scroll = await page.evaluate("""() => {
            const p = document.getElementById('letterPaper');
            const cols = [...document.querySelectorAll('.letter-col-body')];
            return cols.length===2 && [p,...cols].every(c => c.clientHeight>0 && c.scrollHeight <= c.clientHeight + 2 && c.scrollWidth<=c.clientWidth+2);
        }""")
        has_raw_asterisks = "**" in letter_txt
        letter_ok = (
            p_count == 19
            and no_letter_scroll
            and paragraphs == expected
            and not has_raw_asterisks
        )
        await page.screenshot(path=str(OUT / "verify_08_letter.png"))

        # 6. 收起信件回到大厅，验证五节红礼盒全部从火车消失、五份礼物在大厅各就各位（含面对观众微笑的小熊）
        await page.locator("#letterBack:visible,#letterclose:visible").first.click()
        await page.wait_for_timeout(800)
        await page.screenshot(path=str(OUT / "verify_10_hall_all_placed.png"))

        # 7. 默认观赏，点击写下心愿后再输入
        await page.locator("#wishbtn").click()
        await page.wait_for_timeout(1400)
        wish_on = await page.locator("#wish").evaluate("(e) => e.classList.contains('on')")
        wish_input_available = (await page.locator("#wish input").count()) == 1
        wish_input_hidden_by_default = await page.locator("#wishForm").evaluate("(e) => e.hidden")
        sky_wish = await page.locator("#skyWishText").inner_text()
        sky_blessing = await page.locator("#skyBlessing").inner_text()
        await page.screenshot(path=str(OUT / "verify_09_wish_fireworks.png"))
        await page.click('#writeWish')
        await page.fill('#personalWish','愿明年，我们都被温柔以待。')
        await page.press('#personalWish','Enter')
        await page.wait_for_function("() => skyDedication.textContent.includes('被温柔以待') && Number(skyDedication.style.opacity) > .3")

        # 7. 测试照片抽屉（支持 8 张与 4 张模式）
        await page.locator("#wishclose").click()
        await page.wait_for_timeout(400)
        await page.locator("#photos").click()
        await page.wait_for_timeout(300)
        slots_8 = await page.locator("#uploadList .memory-frame:visible").count()
        await page.locator("#mode4").click()
        await page.wait_for_timeout(200)
        slots_4 = await page.locator("#uploadList .memory-frame:visible").count()
        await page.locator("#uploadClose").click()

        # 8. 测试重播清理全部状态
        await page.locator("#restart").click()
        await page.wait_for_timeout(600)
        back_cover = await page.locator("#frame").evaluate("(e) => e.classList.contains('cover-mode')")

        await browser.close()

    report = {
        "cover_luma": cover_luma,
        "in_cinematic": in_cinematic,
        "cine_progress_seconds": [cine_time_1, cine_time_2],
        "letter_fits": no_letter_scroll,
        "letter_characters": len(letter_txt),
        "in_hall": in_hall,
        "gift_count": gift_count,
        "letter_on": letter_on,
        "letter_paragraphs": p_count,
        "letter_exact_ok": letter_ok,
        "has_raw_asterisks": has_raw_asterisks,
        "wish_on": wish_on,
        "wish_input_available": wish_input_available,
        "wish_input_hidden_by_default": wish_input_hidden_by_default,
        "sky_wish": sky_wish,
        "sky_blessing": sky_blessing,
        "photo_modes": {"mode8": slots_8, "mode4": slots_4},
        "restart_ok": back_cover,
        "console_errors": console_errors,
        "page_errors": page_errors,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    (OUT / "verify_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2),encoding='utf8')
    assert cover_luma > 35 and cine_time_2 > cine_time_1 + .6
    assert (slots_8,slots_4) == (8,4)
    assert in_cinematic and in_hall and gift_count == 5 and letter_on and letter_ok and wish_on and wish_input_available and wish_input_hidden_by_default and back_cover
    assert len(console_errors) == 0 and len(page_errors) == 0


if __name__ == "__main__":
    asyncio.run(main())
