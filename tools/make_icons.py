#!/usr/bin/env python3
"""이전수당 아이콘(PNG)·OG 이미지 생성 — favicon.svg를 브라우저로 렌더해 PNG로 저장.

사용: python3 work/venture/relocate_benefit/tools/make_icons.py
"""
from __future__ import annotations

import os
import pathlib

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/root/usr/lib/x86_64-linux-gnu")
os.environ.setdefault("TMPDIR", "/workspace/tmp/pw")
os.environ.setdefault("FONTCONFIG_FILE", "/workspace/work/venture/fonts.conf")
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SVG = (ASSETS / "favicon.svg").read_text(encoding="utf-8")


def page_html(body: str, w: int, h: int, bg: str = "transparent") -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<style>
  html,body{{margin:0;padding:0;background:{bg};}}
  .box{{width:{w}px;height:{h}px;display:grid;place-items:center;overflow:hidden}}
  .box svg{{width:100%;height:100%;display:block}}
  body{{font-family:"Pretendard Variable",Pretendard,sans-serif;-webkit-font-smoothing:antialiased}}
</style></head><body>{body}</body></html>"""


def main() -> int:
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--force-color-profile=srgb"])
        pg = b.new_page(viewport={"width": 1200, "height": 900}, device_scale_factor=1)

        for size in (192, 512):
            pg.set_viewport_size({"width": size, "height": size})
            pg.set_content(page_html(f'<div class="box" style="width:{size}px;height:{size}px">{SVG}</div>', size, size))
            pg.wait_for_timeout(120)
            pg.screenshot(path=str(ASSETS / f"icon-{size}.png"), omit_background=True,
                          clip={"x": 0, "y": 0, "width": size, "height": size})
            print(f"icon-{size}.png")

        size = 512
        pg.set_viewport_size({"width": size, "height": size})
        inner = int(size * 0.78)
        pg.set_content(page_html(
            f'<div class="box" style="width:{size}px;height:{size}px;background:linear-gradient(150deg,#14463A,#051712)">'
            f'<div style="width:{inner}px;height:{inner}px">{SVG}</div></div>', size, size, "#0B2B22"))
        pg.wait_for_timeout(120)
        pg.screenshot(path=str(ASSETS / "icon-maskable-512.png"), clip={"x": 0, "y": 0, "width": size, "height": size})
        print("icon-maskable-512.png")

        size = 180
        pg.set_viewport_size({"width": size, "height": size})
        inner = int(size * 0.92)
        pg.set_content(page_html(
            f'<div class="box" style="width:{size}px;height:{size}px;background:#0B2B22">'
            f'<div style="width:{inner}px;height:{inner}px">{SVG}</div></div>', size, size, "#0B2B22"))
        pg.wait_for_timeout(120)
        pg.screenshot(path=str(ASSETS / "apple-touch-icon.png"), clip={"x": 0, "y": 0, "width": size, "height": size})
        print("apple-touch-icon.png")

        og = f"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<style>
html,body{{margin:0;width:1200px;height:630px;overflow:hidden;background:#051712;
  font-family:"Pretendard Variable",Pretendard,sans-serif;-webkit-font-smoothing:antialiased}}
.wrap{{position:relative;width:1200px;height:630px;padding:60px 68px;box-sizing:border-box;color:#E4F0EA;
  background:
    radial-gradient(85% 120% at 100% 0%,rgba(242,200,121,.26),transparent 55%),
    radial-gradient(70% 100% at 0% 100%,rgba(143,216,185,.18),transparent 60%),
    linear-gradient(150deg,#14463A,#0B2B22 58%,#051712);overflow:hidden}}
.line{{position:absolute;left:0;right:0;top:0;height:2px;background:linear-gradient(90deg,transparent,#F2C879,transparent)}}
.brand{{display:flex;align-items:center;gap:16px;position:relative}}
.brand svg{{width:72px;height:72px}}
.brand b{{display:block;font-size:32px;font-weight:800;letter-spacing:-.03em;line-height:1.1;color:#fff}}
.brand i{{display:block;font-style:normal;font-size:12.5px;letter-spacing:.22em;color:#F2C879;font-weight:700;margin-top:5px}}
h1{{position:relative;margin:34px 0 0;font-size:62px;line-height:1.14;letter-spacing:-.045em;font-weight:840;color:#fff}}
h1 em{{font-style:normal;color:#F2C879;text-shadow:0 0 34px rgba(242,200,121,.28)}}
p{{position:relative;margin:18px 0 0;font-size:21px;color:#B14D6CD;color:#B9D2C6;letter-spacing:-.02em;line-height:1.5}}
.chips{{position:absolute;left:68px;bottom:56px;display:flex;gap:10px}}
.chip{{font-size:15px;font-weight:700;color:#DCEAE2;background:rgba(255,255,255,.08);
  border:1px solid rgba(255,255,255,.16);border-radius:999px;padding:9px 16px;letter-spacing:-.01em}}
.panel{{position:absolute;right:60px;top:142px;width:392px;border-radius:24px;padding:24px 24px 22px;
  background:rgba(14,58,46,.82);border:1px solid rgba(242,200,121,.4);box-shadow:0 30px 60px -30px rgba(0,0,0,.7)}}
.panel .ph{{display:flex;justify-content:space-between;align-items:baseline;color:#BFD8CC;font-size:15px;font-weight:700}}
.panel .ph b{{font-size:24px;color:#fff;font-weight:830;letter-spacing:-.03em}}
.row{{display:grid;grid-template-columns:92px 1fr 62px;gap:10px;align-items:center;margin-top:16px}}
.row span{{font-size:14px;color:#DCEAE2;font-weight:650}}
.row i{{height:15px;border-radius:99px;background:rgba(255,255,255,.09);display:block;position:relative;overflow:hidden}}
.row i:after{{content:"";position:absolute;left:0;top:0;bottom:0;border-radius:99px;width:var(--w)}}
.row.r1 i:after{{background:linear-gradient(90deg,#3FAE86,#1F7A5C)}}
.row.r2 i:after{{background:linear-gradient(90deg,#F2CE86,#D2952B)}}
.row.r3 i:after{{background:linear-gradient(90deg,#7ED0B3,#2B9370)}}
.row em{{font-style:normal;text-align:right;font-size:14px;font-weight:760;color:#fff}}
.total{{margin-top:20px;padding-top:16px;border-top:1px solid rgba(255,255,255,.12);display:flex;justify-content:space-between;align-items:baseline}}
.total span{{font-size:14px;color:#BFD8CC;font-weight:650}}
.total b{{font-size:30px;color:#F2C879;font-weight:840;letter-spacing:-.03em}}
.foot{{position:absolute;left:68px;bottom:26px;font-size:13px;color:#7FA694;font-weight:600}}
</style></head><body><div class="wrap">
<div class="line"></div>
<div class="brand">{SVG}<span><b>이전수당</b><i>RELOCATE BENEFIT</i></span></div>
<h1>지방으로 옮기면,<br><em>2년에 2,510만</em></h1>
<p>이주 20만 + 조기 25~50만 + 원거리 10~20만 + 이사비 350만<br>3개만 고르면 24개월 누적과 취득세 감면까지</p>
<div class="chips"><span class="chip">최대 월 90만</span><span class="chip">1차 630만 대비 3.98배</span><span class="chip">무료 · 서버 전송 0</span></div>
<div class="panel">
  <div class="ph"><span>월 수당 합계</span><b>월 90만</b></div>
  <div class="row r1"><span>이주수당</span><i style="--w:40%"></i><em>20만</em></div>
  <div class="row r2"><span>조기이전</span><i style="--w:100%"></i><em>50만</em></div>
  <div class="row r3"><span>원거리</span><i style="--w:40%"></i><em>20만</em></div>
  <div class="total"><span>이사비 포함 (24개월)</span><b>2,510만원</b></div>
</div>
<div class="foot">2026-12-23 국토교통부 발표 기준 · 확인일 2026-12-25 · 참고용</div>
</div></body></html>"""
        pg.set_viewport_size({"width": 1200, "height": 630})
        pg.set_content(og)
        pg.wait_for_timeout(900)
        pg.screenshot(path=str(ASSETS / "og.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 630})
        print("og.png")
        b.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
