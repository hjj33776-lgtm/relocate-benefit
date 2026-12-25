#!/usr/bin/env python3
"""이전수당 로컬 스크린샷 — 전 폭(320~1440)·상태별·다크모드 육안 검수용."""
from __future__ import annotations

import functools
import http.server
import os
import pathlib
import socketserver
import threading

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/root/usr/lib/x86_64-linux-gnu")
os.environ.setdefault("TMPDIR", "/workspace/tmp/pw")
os.environ["FONTCONFIG_FILE"] = "/workspace/work/venture/fonts.conf"
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent
SHOTS = ROOT / "screenshots"
PORT = 8977


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main() -> int:
    SHOTS.mkdir(exist_ok=True)
    srv = serve()
    base = f"http://127.0.0.1:{PORT}/index.html"
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--force-color-profile=srgb"])
        for w, h in [(1280, 800), (1440, 900), (320, 720), (360, 760), (390, 844), (412, 892), (768, 900)]:
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, locale="ko-KR",
                                is_mobile=w < 700, has_touch=w < 700)
            pg = ctx.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base, wait_until="load")
            pg.wait_for_timeout(900)
            pg.screenshot(path=str(SHOTS / f"w{w}-top.png"))
            pg.evaluate("document.querySelector('#scan').scrollIntoView()")
            pg.wait_for_timeout(500)
            pg.screenshot(path=str(SHOTS / f"w{w}-scan.png"))
            pg.locator("#result").screenshot(path=str(SHOTS / f"w{w}-result.png"))
            pg.evaluate("document.querySelector('#structure').scrollIntoView()")
            pg.wait_for_timeout(400)
            pg.screenshot(path=str(SHOTS / f"w{w}-structure.png"))
            pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            pg.wait_for_timeout(500)
            pg.screenshot(path=str(SHOTS / f"w{w}-foot.png"))
            print(f"w{w} scrollWidth={pg.evaluate('document.documentElement.scrollWidth')} errs={errs[:2]}")
            ctx.close()

        # 최대값 + 취득세 펼침 (PC 1280×900)
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(base, wait_until="load")
        pg.wait_for_timeout(700)
        pg.evaluate("document.querySelector('#scan').scrollIntoView()")
        pg.wait_for_timeout(400)
        pg.evaluate("document.querySelector('#tax-box').open = true")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS / "pc-result-tax.png"))
        pg.evaluate("document.querySelector('#cash-box').open = true")
        pg.locator("#result").screenshot(path=str(SHOTS / "pc-result-full.png"))
        ctx.close()

        # 다크모드 390
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, locale="ko-KR",
                            color_scheme="dark", is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.goto(base, wait_until="load")
        pg.wait_for_timeout(700)
        pg.screenshot(path=str(SHOTS / "w390-dark-top.png"))
        pg.evaluate("document.querySelector('#scan').scrollIntoView()")
        pg.wait_for_timeout(400)
        pg.screenshot(path=str(SHOTS / "w390-dark-result.png"))
        print("dark body-bg=", pg.evaluate("getComputedStyle(document.body).backgroundColor"))
        ctx.close()
        b.close()
    srv.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
