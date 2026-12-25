#!/usr/bin/env python3
"""라이브(https://move.pickteller.com/) 필수 스크린샷 4장 + 전체 결과.

  screenshots/shot_live_pc_top.png      1280×800 상단
  screenshots/shot_live_pc_result.png   1280×900 최대값 결과(취득세 펼침)
  screenshots/shot_live_mobile_390.png  390×844 모바일
  screenshots/shot_live_dark_390.png    390×844 다크모드
  screenshots/shot_live_pc_result_full.png  (보조) 1280 전체 결과·취득세 펼침 full-page
"""
import os
import pathlib

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/root/usr/lib/x86_64-linux-gnu")
os.environ.setdefault("TMPDIR", "/workspace/tmp/pw")
os.environ.setdefault("FONTCONFIG_FILE", "/workspace/work/venture/fonts.conf")
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "screenshots"
URL = "https://move.pickteller.com/"


def goto(pg):
    last = None
    for _ in range(5):
        try:
            return pg.goto(URL, wait_until="load", timeout=45000)
        except Exception as e:  # noqa: BLE001
            last = e
            pg.wait_for_timeout(2000)
    raise last


def main() -> int:
    SHOTS.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--force-color-profile=srgb"])

        # 1) PC 1280×800 상단
        ctx = b.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1, locale="ko-KR")
        pg = ctx.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        goto(pg)
        pg.wait_for_timeout(1300)
        pg.screenshot(path=str(SHOTS / "shot_live_pc_top.png"))
        pg.screenshot(path=str(SHOTS / "shot_move_domain_pc.png"))
        print("pc_top", pg.title(), "scrollWidth", pg.evaluate("document.documentElement.scrollWidth"), "errs", errs[:2])
        ctx.close()

        # 2) PC 1280×900 최대값 결과 + 취득세 펼침
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1, locale="ko-KR")
        pg = ctx.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        goto(pg)
        pg.wait_for_timeout(1100)
        pg.evaluate("document.getElementById('tax-box').open = true")
        pg.wait_for_timeout(300)
        # (a) 최대값 요약(판정·KPI) + 취득세 열림 상태
        y_top = pg.evaluate("Math.round(document.getElementById('verdict').getBoundingClientRect().top + scrollY - 72)")
        pg.evaluate(f"window.scrollTo(0, {y_top})")
        pg.wait_for_timeout(350)
        pg.screenshot(path=str(SHOTS / "shot_live_pc_result.png"))
        print("pc_result", "scrollY", pg.evaluate("Math.round(scrollY)"), "errs", errs[:2])
        # (b) 취득세 계산기 펼침 본문
        y_tax = pg.evaluate("Math.round(document.getElementById('tax-box').getBoundingClientRect().bottom + scrollY - 900 + 18)")
        pg.evaluate(f"window.scrollTo(0, {y_tax})")
        pg.wait_for_timeout(350)
        pg.screenshot(path=str(SHOTS / "shot_live_pc_result_tax.png"))
        # (c) 보조: 결과 전체 full-page
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(200)
        pg.locator("#result").screenshot(path=str(SHOTS / "shot_live_pc_result_full.png"))
        ctx.close()

        # 3) 모바일 390×844
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, locale="ko-KR",
                            is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        goto(pg)
        pg.wait_for_timeout(1200)
        pg.screenshot(path=str(SHOTS / "shot_live_mobile_390.png"))
        pg.screenshot(path=str(SHOTS / "shot_move_mobile_390.png"))
        print("mobile", pg.evaluate("document.documentElement.scrollWidth"), "errs", errs[:2])
        ctx.close()

        # 4) 다크모드 390×844
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, locale="ko-KR",
                            color_scheme="dark", is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        goto(pg)
        pg.wait_for_timeout(1200)
        pg.screenshot(path=str(SHOTS / "shot_live_dark_390.png"))
        print("dark", pg.evaluate("getComputedStyle(document.body).backgroundColor"), "errs", errs[:2])
        ctx.close()
        b.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
