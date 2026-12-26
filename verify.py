#!/usr/bin/env python3
"""이전수당(RELOCATE BENEFIT) 자체 검수 — 정적 문구·고지·엔진 전수 대조·화면 조작·폭·다크모드·인쇄·라이브 자산.

사용:
  python3 work/venture/relocate_benefit/verify.py                  # 로컬 (index.html + 로컬 서버)
  python3 work/venture/relocate_benefit/verify.py --live           # https://move.pickteller.com/
  python3 work/venture/relocate_benefit/verify.py --live <URL>
"""
from __future__ import annotations

import functools
import http.server
import json
import math
import os
import pathlib
import re
import socketserver
import sys
import threading
import urllib.request

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/root/usr/lib/x86_64-linux-gnu")
os.environ.setdefault("TMPDIR", "/workspace/tmp/pw")
os.environ["FONTCONFIG_FILE"] = "/workspace/work/venture/fonts.conf"
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent
PORT = 8981
LIVE = "https://move.pickteller.com/"
SITE_URL = LIVE
SHOTS = ROOT / "screenshots"


class Report:
    def __init__(self):
        self.passed = 0
        self.failed = []

    def check(self, cond: bool, name: str, detail: str = ""):
        if cond:
            self.passed += 1
        else:
            self.failed.append(f"{name}" + (f" — {detail}" if detail else ""))


# ── 독립 참조 모델 ───────────────────────────────────────────────────────
MIG = 20
EARLY = {"family": 50, "single": 25, "none": 0}
REMOTE = {"far": 20, "mid": 10, "other": 0}
MONTHS = 24
MOVE_CAP = 350
FIRST_WAVE = 630
MIN_TAX = 2_000_000
MIN_RATE = 0.85


def jsround(x: float) -> int:
    return math.floor(x + 0.5) if x >= 0 else -math.floor(-x + 0.5)


def pnum(v) -> float:
    if v is None or v == "":
        return 0.0
    try:
        n = float(v)
    except (TypeError, ValueError):
        return 0.0
    return n if math.isfinite(n) else 0.0


def ref_calc(region: str, move: str, cost) -> dict:
    if region not in REMOTE:
        region = "far"
    if move not in EARLY:
        move = "family"
    mig, early, remote = MIG, EARLY[move], REMOTE[region]
    monthly = mig + early + remote
    allow = monthly * MONTHS
    c = max(0.0, pnum(cost))
    moving = min(c, MOVE_CAP)
    over = max(0.0, c - MOVE_CAP)
    total = allow + moving
    return {
        "monthly": monthly, "allow": allow, "moving": moving, "over": over, "total": total,
        "ratio": total / FIRST_WAVE,
        "migTotal": mig * MONTHS, "earlyTotal": early * MONTHS, "remoteTotal": remote * MONTHS,
    }


def ref_rate(price: float) -> float:
    if price <= 0:
        return 0.0
    if price <= 60000:
        return 0.01
    if price <= 90000:
        pct = round((price / 10000 * 2 / 3 - 3), 4)  # JS Math.round(x*1e4)/1e4
        return pct / 100
    return 0.03


def ref_acq(price_in, area_in) -> dict:
    price = max(0.0, pnum(price_in))
    area = max(0.0, pnum(area_in))
    rate = ref_rate(price)
    base = jsround(price * 10000 * rate)
    if 0 < area <= 85:
        area_rate = 1.0
    elif 85 < area <= 102:
        area_rate = 0.75
    elif 102 < area <= 135:
        area_rate = 0.625
    else:
        area_rate = 0.0
    capped = (area_rate == 1.0 and base > MIN_TAX)
    applied = MIN_RATE if capped else area_rate
    relief = jsround(base * applied)
    return {"rate": rate, "baseTax": base, "areaRate": area_rate, "appliedRate": applied,
            "capped": capped, "relief": relief, "payable": base - relief}


# ── 정적 검사 ────────────────────────────────────────────────────────────
def static_checks(html: str, rep: Report):
    rep.check("__SITE_URL__" not in html and "<!--PF_" not in html and "__APP_" not in html and "__PF_" not in html,
              "정적: 자리표시자 전부 치환")
    rep.check(f'<link rel="canonical" href="{SITE_URL}">' in html, "정적: canonical = SITE_URL")
    rep.check('property="og:title"' in html and 'property="og:image"' in html and 'name="twitter:card"' in html,
              "정적: OG·트위터 카드")
    rep.check('"@type":"WebApplication"' in html and '"@type":"FAQPage"' in html, "정적: JSON-LD WebApplication·FAQPage")
    rep.check('rel="manifest" href="manifest.webmanifest"' in html, "정적: manifest 링크")
    rep.check('assets/favicon.svg' in html and 'apple-touch-icon' in html, "정적: 파비콘·애플 아이콘")

    # 패밀리 바 23칩
    nav = html[html.find('<nav class="pf-family"'):]
    nav = nav[:nav.find("</nav>")]
    chips = re.findall(r'<a class="pf-tool[^"]*"', nav)
    rep.check(len(chips) == 23, "정적: 패밀리 바 23칩", str(len(chips)))
    rep.check(nav.count('class="pf-tool is-here" aria-current="page" href="./"') == 1, "정적: 현재 도구 is-here 1개")
    rep.check('class="pf-tool is-hub"' in nav and "https://pickteller.com/" in nav, "정적: 허브 칩 is-hub")
    for sub in ("tax", "forms", "quote", "payout", "seller", "homeshop", "care", "stay", "pension", "chairstack",
                "benefit", "saju", "vitals", "imo", "exit", "lighthouse", "jeonse", "customs", "rental", "alba", "implant"):
        rep.check(f"https://{sub}.pickteller.com/" in nav, f"정적: 패밀리 링크 {sub}")

    # 필수 문구·고지
    must = [
        "174개 기관", "3만 5,000명", "7만 5,000명", "3,300억", "55개", "38개",
        "이주수당", "월 20만", "480만원", "조기이전수당", "월 25~50만", "1,200만", "600만원",
        "원거리 이전수당", "월 10~20만", "480만 / 240만", "최대 350만", "150만원", "630만원",
        "2,510만원", "2,160만원", "약 3.98배", "90만원",
        "기관 안내 확인", "충남·경북·울산·부산·대구·경남", "2027년 상반기", "특별공급", "특공",
        "신용회복위원회", "2027년 하반기",
        "85㎡ 이하 면제", "102㎡", "75%", "135㎡", "62.5%", "지방세특례제한법 제81조", "제177조의2",
        "최소납부세제", "200만원", "85%", "2028-12-31", "1가구 1주택", "3개월", "3년 이상",
        "위택스", "지방교육세", "농어촌특별세",
        "확인일 2026-12-25", "2026-12-23", "공식 서비스가 아닌", "참고용", "서버로 전송되지 않습니다",
    ]
    for m in must:
        rep.check(m in html, f"정적: 문구 '{m}'")

    # 링크
    for u in ("https://www.molit.go.kr/USR/NEWS/m_71/dtl.jsp?id=95092788",
              "https://www.korea.kr/briefing/policyBriefingView.do?newsId=156795115",
              "https://www.korea.kr/news/policyNewsView.do?newsId=148978617",
              "https://www.etoday.co.kr/news/view/2664951",
              "https://news.kbs.co.kr/news/pc/view/view.do?ncd=8747300",
              "https://www.law.go.kr/LSW/lsLawLinkInfo.do?chrClsCd=010202&amp;lsJoLnkSeq=1000175727",
              "https://www.law.go.kr/LSW/lsLinkProc.do?chrClsCd=010202&amp;joNo=017702000",
              "https://www.newsis.com/view/NISX20261223_0003920631"):
        rep.check(u in html, f"정적: 1차 출처 링크 {u[:58]}")
    for u in ("https://exit.pickteller.com/", "https://jeonse.pickteller.com/", "https://rental.pickteller.com/",
              "https://tax.pickteller.com/", "https://pickteller.com/"):
        rep.check(f'href="{u}"' in html, f"정적: 연계 링크 {u}")

    # 구조물
    rep.check(html.count("<details") >= 12, "정적: details 접기(FAQ 10 + 취득세 + 현금흐름)", str(html.count("<details")))
    rep.check('id="tax-box"' in html and 'id="cash-box"' in html, "정적: 취득세·현금흐름 접기")
    rep.check('id="house-price"' in html and 'id="house-area"' in html, "정적: 취득세 입력 2개")
    rep.check('data-area="59"' in html and 'data-area="84"' in html and 'data-area="99"' in html
              and 'data-area="114"' in html and 'data-area="135"' in html, "정적: 면적 빠른 칩 5개")
    rep.check('data-cost="100"' in html and 'data-cost="350"' in html, "정적: 이사비 칩 100·350")
    rep.check('id="share-btn"' in html and 'id="print-btn"' in html, "정적: 복사·인쇄 버튼")
    rep.check(html.count('type="radio" name="region"') == 3 and html.count('type="radio" name="move"') == 3, "정적: 권역 3 · 이사 형태 3 라디오")

    # 토큰 대비(정적 WCAG)
    def lum(hexs):
        h = hexs.lstrip("#")
        r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
    def cr(a, b):
        la, lb = lum(a), lum(b)
        hi, lo = max(la, lb), min(la, lb)
        return (hi + 0.05) / (lo + 0.05)
    pairs = [("본문/canvas", "#3F5049", "#F4F2EC", 4.5), ("본문/카드", "#3F5049", "#FFFFFF", 4.5),
             ("muted/카드", "#5C6E65", "#FFFFFF", 4.5), ("ink/카드", "#14231E", "#FFFFFF", 7),
             ("green-deep/그린팔레", "#14563F", "#E2F0E9", 4.5), ("amber-deep/앰버팔레", "#7A4E08", "#FFF2D8", 4.5),
             ("coral-deep/코랄팔레", "#9E3A1B", "#FDECE6", 4.5), ("hero 본문/딥그린", "#C4D6CD", "#0B2B22", 4.5),
             ("hero 노트/딥그린", "#9CB4A9", "#0B2B22", 4.5), ("hero 앰버/딥그린", "#F2C879", "#0B2B22", 4.5),
             ("footer 링크/딥그린", "#C8DDD3", "#0B2B22", 4.5)]
    for name, fg, bg, need in pairs:
        rep.check(cr(fg, bg) >= need, f"정적: 대비 {name} ≥ {need}", f"{cr(fg, bg):.2f}")

    # 동기화된 자산·설정
    rep.check((ROOT / ".nojekyll").exists(), "정적: .nojekyll")
    rep.check((ROOT / "CNAME").exists() and (ROOT / "CNAME").read_text(encoding="utf-8").strip() == "move.pickteller.com",
              "정적: CNAME = move.pickteller.com")
    rob = (ROOT / "robots.txt").read_text(encoding="utf-8")
    rep.check("Sitemap: " + SITE_URL + "sitemap.xml" in rob, "정적: robots sitemap")
    sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    rep.check(f"<loc>{SITE_URL}</loc>" in sm, "정적: sitemap loc")
    man = json.loads((ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))
    rep.check(man.get("name", "").startswith("이전수당") and man.get("theme_color") == "#0B2B22"
              and any(i.get("purpose") == "maskable" for i in man.get("icons", []))
              and any(i.get("src") == "assets/favicon.svg" for i in man.get("icons", [])),
              "정적: manifest 이름·테마·아이콘")
    for f in ("assets/icon-192.png", "assets/icon-512.png", "assets/icon-maskable-512.png",
              "assets/apple-touch-icon.png", "assets/og.png", "assets/favicon.svg"):
        rep.check((ROOT / f).exists() and (ROOT / f).stat().st_size > 500, f"정적: 자산 {f}")
    rep.check('content="__' not in html and "TODO" not in html, "정적: 미완성 표시 없음")


# ── 엔진 전수 대조 ───────────────────────────────────────────────────────
def engine_checks(pg, rep: Report):
    # ① calc: 권역 3 × 이사 형태 3 × 이사비 경계 8 = 72
    n = 0
    bad = []
    for region in ("far", "mid", "other"):
        for move in ("family", "single", "none"):
            for cost in (0, 150, 350, 400, -10, "", "abc", 1200):
                got = pg.evaluate("([r,m,c]) => window.RelocateBenefit.calc(r,m,c)", [region, move, cost])
                exp = ref_calc(region, move, cost)
                n += 1
                for k in ("monthlyTotal", "allowTotal", "moving", "over", "total"):
                    if abs(got[k] - exp[{"monthlyTotal": "monthly", "allowTotal": "allow"}.get(k, k)]) > 1e-9:
                        bad.append((region, move, cost, k, got[k], exp[k]))
                if abs(got["ratio"] - exp["ratio"]) > 1e-12:
                    bad.append((region, move, cost, "ratio", got["ratio"], exp["ratio"]))
                for k in ("migTotal", "earlyTotal", "remoteTotal"):
                    if got[k] != exp[k]:
                        bad.append((region, move, cost, k, got[k], exp[k]))
    rep.check(not bad, f"엔진: calc {n}건 전수 일치", str(bad[:3]))

    # ② 최대값 상수
    mx = pg.evaluate("window.RelocateBenefit.calc('far','family',350)")
    rep.check(mx["monthlyTotal"] == 90 and mx["allowTotal"] == 2160 and mx["total"] == 2510
              and abs(mx["ratio"] - 2510 / 630) < 1e-12, "엔진: 최대 월 90 · 24개월 2,160 · 이사비 포함 2,510 · 630 대비", str(mx))
    rep.check(round(mx["ratio"], 2) == 3.98, "엔진: 배수 3.98")

    # ③ acq: 면적 경계 12 × 가격 11 = 132
    prices = [0, 20000, 30000, 60000, 60000.01, 75000, 90000, 90000.01, 150000, -100, ""]
    areas = [0, 59, 84, 85, 85.1, 102, 102.1, 135, 135.1, -5, "", "abc"]
    bad = []
    m = 0
    for pr in prices:
        for ar in areas:
            got = pg.evaluate("([p,a]) => window.RelocateBenefit.acq(p,a)", [pr, ar])
            exp = ref_acq(pr, ar)
            m += 1
            for k in ("rate", "baseTax", "areaRate", "appliedRate", "capped", "relief", "payable"):
                gv, ev = got[k], exp[k]
                if isinstance(ev, float):
                    if abs(gv - ev) > 1e-9:
                        bad.append((pr, ar, k, gv, ev))
                elif gv != ev:
                    bad.append((pr, ar, k, gv, ev))
    rep.check(not bad, f"엔진: 취득세 {m}건 전수 일치", str(bad[:3]))

    # ④ 면적 경계 감면율 단언
    cases = [(59, 1.0), (84, 1.0), (85, 1.0), (85.01, 0.75), (85.1, 0.75), (102, 0.75), (102.01, 0.625),
             (102.1, 0.625), (135, 0.625), (135.01, 0.0), (135.1, 0.0)]
    ok = True
    for ar, erate in cases:
        g = pg.evaluate("a => window.RelocateBenefit.acq(50000, a).areaRate", ar)
        if abs(g - erate) > 1e-12:
            ok = False
    rep.check(ok, "엔진: 면적 경계 59/84/85/85.1/102/135/135.1 감면율")
    # ⑤ 최소납부세제 경계: 2억(취득세 200만) 이하는 전액, 2억 초과는 85%
    lo = pg.evaluate("window.RelocateBenefit.acq(20000, 84)")
    hi = pg.evaluate("window.RelocateBenefit.acq(20000.01, 84)")
    rep.check(lo["capped"] is False and lo["relief"] == 2_000_000, "엔진: 200만원 이하 면제 유지", str(lo))
    rep.check(hi["capped"] is True and hi["appliedRate"] == 0.85 and hi["relief"] < hi["baseTax"],
              "엔진: 200만원 초과 → 최소납부세제 85%", str(hi))
    # ⑥ 6억~9억 세율식
    r75 = pg.evaluate("window.RelocateBenefit.acq(75000, 84)")
    r9 = pg.evaluate("window.RelocateBenefit.acq(90000, 84)")
    rep.check(abs(r75["rate"] - 0.02) < 1e-12 and abs(r9["rate"] - 0.03) < 1e-12,
              "엔진: 6억~9억 세율식 (7.5억=2%, 9억=3%)", f"{r75['rate']} {r9['rate']}")
    # ⑦ 상수 노출
    d = pg.evaluate("window.RelocateBenefit.D")
    rep.check(d["MIG"] == 20 and d["EARLY"] == {"family": 50, "single": 25, "none": 0}
              and d["REMOTE"] == {"far": 20, "mid": 10, "other": 0} and d["MONTHS"] == 24
              and d["MOVE_CAP"] == 350 and d["FIRST_WAVE"] == 630 and d["MIN_TAX"] == 2000000,
              "엔진: 규정 상수", str(d)[:200])


# ── 브라우저 검사 ────────────────────────────────────────────────────────
def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))

    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Q, directory=str(ROOT))
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def goto_retry(pg, url, **kw):
    last = None
    for _ in range(4):
        try:
            return pg.goto(url, **kw)
        except Exception as e:  # noqa: BLE001
            last = e
            pg.wait_for_timeout(1500)
    raise last


def txt(pg, sel):
    return pg.locator(sel).inner_text()


def browser_checks(base: str, rep: Report, live: bool):
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--force-color-profile=srgb"])
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1, locale="ko-KR")
        pg = ctx.new_page()
        errs, hosts = [], set()

        def on_req(r):
            m = re.match(r"https?://([^/]+)", r.url)
            if m:
                hosts.add(m.group(1).split(":")[0])
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("request", on_req)
        goto_retry(pg, base, wait_until="load")
        pg.wait_for_timeout(1100)

        rep.check(not errs, "브라우저: 콘솔·페이지 오류 0", str(errs[:3]))
        allowed = {"127.0.0.1", "cdn.jsdelivr.net"}
        if live:
            allowed.add(re.match(r"https?://([^/]+)/", base).group(1))
        ext = hosts - allowed
        rep.check(not ext, "브라우저: 외부 요청은 웹폰트뿐", str(sorted(ext)))

        engine_checks(pg, rep)

        # 기본 상태
        st0 = pg.evaluate("window.RelocateBenefit.state()")
        rep.check(st0["region"] == "far" and st0["move"] == "family" and st0["moveCost"] == "350"
                  and st0["housePrice"] == "50000" and st0["houseArea"] == "84", "기본 상태: 전라·경상·제주 · 가족 · 350 · 5억 · 84㎡", str(st0))
        rep.check(pg.is_checked("#rg-far") and pg.is_checked("#mv-family"), "기본: 라디오 선택")
        rep.check("총 2,510만원" in txt(pg, "#v-main") and "2,160만원" in txt(pg, "#v-main") + txt(pg, "#v-sub") and "350만원" in txt(pg, "#v-sub"),
                  "기본: 결과 '총 2,510만원'", txt(pg, "#v-main") + " / " + txt(pg, "#v-sub")[:120])
        sub = txt(pg, "#v-sub")
        rep.check("월 수당 90만원" in sub and "약 3.98배" in sub, "기본: vsub 월 90만·3.98배", sub[:150])
        vc = txt(pg, "#v-chips")
        rep.check("월 수당 90만원" in vc and "24개월 2,160만원" in vc and "이사비 350만원" in vc and "전라·경상·제주" in vc, "기본: 결과 칩", vc.replace("\n", " | "))
        rep.check(txt(pg, "#k-monthly").strip() == "90만원" and "이주 20 + 조기 50 + 원거리 20" in txt(pg, "#k-monthly-s"), "기본: KPI 월 90만원", txt(pg, "#k-monthly"))
        rep.check(txt(pg, "#k-allow").strip() == "2,160만원" and "90만원 × 24개월" in txt(pg, "#k-allow-s"), "기본: KPI 24개월 2,160만원")
        rep.check(txt(pg, "#k-total").strip() == "2,510만원" and "수당 2,160만원 + 이사비 350만원" in txt(pg, "#k-total-s"), "기본: KPI 총액 2,510만원")
        rep.check(txt(pg, "#k-ratio").strip() == "약 3.98배" and "+1,880만원" in txt(pg, "#k-ratio-s"), "기본: KPI 배수 약 3.98배")
        rep.check(pg.locator("#bars .bar-row").count() == 4, "기본: 분해 바 4개")
        bars = txt(pg, "#bars")
        rep.check("480만원" in bars and "1,200만원" in bars and "20만" in bars and "50만" in bars and "350만원" in bars, "기본: 분해 값 480/1,200/480/350", bars.replace("\n", " | ")[:160])
        fn = txt(pg, "#fixed-notes")
        rep.check("조기’ 기준 시점" in fn or "조기‘ 기준 시점" in fn or "기준 시점" in fn, "기본: 고정 고지 — 조기 기준 시점")
        rep.check("특별공급" in fn and "소속 기관 인사·총무" in fn and "참고용" in fn, "기본: 고정 고지 — 특공 제외·인사·총무·참고용")

        # 월별 표
        rep.check(pg.locator("#cash-box").get_attribute("open") is None, "접기: 월별 표 기본 닫힘")
        pg.click("#cash-box > summary"); pg.wait_for_timeout(250)
        rep.check(pg.locator("#cash-box").get_attribute("open") is not None, "접기: 월별 표 클릭하면 펼침")
        rep.check(pg.locator("#cf-body tr").count() == 24, "현금흐름: 24행", str(pg.locator("#cf-body tr").count()))
        rep.check(txt(pg, "#cf-body tr:first-child").split() == ["1개월", "20만", "50만", "20만", "90만"], "현금흐름 1개월 행", txt(pg, "#cf-body tr:first-child"))
        rep.check(txt(pg, "#cf-body tr:last-child").split() == ["24개월", "20만", "50만", "20만", "2,160만"], "현금흐름 24개월 행", txt(pg, "#cf-body tr:last-child"))
        rep.check(txt(pg, "#cf-sum-mig").strip() == "480만" and txt(pg, "#cf-sum-early").strip() == "1,200만"
                  and txt(pg, "#cf-sum-rem").strip() == "480만" and txt(pg, "#cf-sum-all").strip() == "2,160만", "현금흐름 합계 480/1,200/480/2,160",
                  f"{txt(pg, '#cf-sum-mig')}/{txt(pg, '#cf-sum-early')}/{txt(pg, '#cf-sum-rem')}/{txt(pg, '#cf-sum-all')}")
        rep.check("2,510만원" in txt(pg, "#cf-note") and "별도" in txt(pg, "#cf-note"), "현금흐름 각주 이사비 별도·총액", txt(pg, "#cf-note")[:120])

        # 취득세
        rep.check(pg.locator("#tax-box").get_attribute("open") is None, "취득세: 기본 접힘")
        pg.click("#tax-box > summary"); pg.wait_for_timeout(250)
        rep.check(pg.locator("#tax-box").get_attribute("open") is not None, "취득세: 클릭하면 펼침")
        rep.check(txt(pg, "#tax-base").strip() == "5,000,000원" and "6억원 이하 1%" in txt(pg, "#tax-base-s"), "취득세 기본: 5,000,000원 · 1%", txt(pg, "#tax-base") + " / " + txt(pg, "#tax-base-s"))
        rep.check(txt(pg, "#tax-rate").strip() == "100% → 85%" and "최소납부세제 85%" in txt(pg, "#tax-rate-s"), "취득세 기본: 100% → 85% (최소납부세제)", txt(pg, "#tax-rate") + " / " + txt(pg, "#tax-rate-s"))
        rep.check(txt(pg, "#tax-relief").strip() == "4,250,000원" and txt(pg, "#tax-pay").strip() == "750,000원", "취득세 기본: 감면 4,250,000 · 납부 750,000")

        # 조작: 면적 칩 99 → 75%
        pg.click('.qchip[data-area="99"]'); pg.wait_for_timeout(200)
        rep.check(pg.input_value("#house-area") == "99" and pg.get_attribute('.qchip[data-area="99"]', "aria-pressed") == "true", "조작: 면적 칩 99 반영")
        rep.check(txt(pg, "#tax-rate").strip() == "75%" and txt(pg, "#tax-relief").strip() == "3,750,000원" and txt(pg, "#tax-pay").strip() == "1,250,000원",
                  "조작: 99㎡ → 75% 감면 3,750,000", txt(pg, "#tax-rate") + " / " + txt(pg, "#tax-relief"))
        pg.click('.qchip[data-area="114"]'); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#tax-rate").strip() == "62.5%" and txt(pg, "#tax-relief").strip() == "3,125,000원", "조작: 114㎡ → 62.5% 감면 3,125,000", txt(pg, "#tax-relief"))
        pg.fill("#house-area", "136"); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#tax-rate").strip() == "0%" and txt(pg, "#tax-relief").strip() == "0원" and "해당 없음" in txt(pg, "#tax-rate-s"),
                  "조작: 136㎡ → 해당 없음", txt(pg, "#tax-rate") + " / " + txt(pg, "#tax-relief"))
        # 가격: 2억(면제 유지) → 2억 초과 최소납부세제
        pg.fill("#house-area", "84"); pg.click('.qchip[data-price="30000"]'); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#tax-base").strip() == "3,000,000원" and txt(pg, "#tax-rate").strip() == "100% → 85%"
                  and txt(pg, "#tax-relief").strip() == "2,550,000원", "조작: 3억·84㎡ → 85% 감면 2,550,000", txt(pg, "#tax-base") + " " + txt(pg, "#tax-relief"))
        pg.fill("#house-price", "20000"); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#tax-base").strip() == "2,000,000원" and txt(pg, "#tax-rate").strip() == "100%"
                  and txt(pg, "#tax-relief").strip() == "2,000,000원" and txt(pg, "#tax-pay").strip() == "0원", "조작: 2억·84㎡ → 전액 면제 2,000,000", txt(pg, "#tax-rate") + " " + txt(pg, "#tax-pay"))
        pg.click('.qchip[data-price="70000"]'); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#tax-base").strip() == "11,666,900원" and "1.67%" in txt(pg, "#tax-base-s"), "조작: 7억 → 1.67% · 11,666,900원", txt(pg, "#tax-base") + " / " + txt(pg, "#tax-base-s"))
        pg.click('.qchip[data-price="100000"]'); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#tax-base").strip() == "30,000,000원" and "9억원 초과 3%" in txt(pg, "#tax-base-s"), "조작: 10억 → 3% · 30,000,000원")
        pg.fill("#house-price", ""); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#tax-base").strip() == "0원" and "주택 가격을 입력" in txt(pg, "#tax-base-s"), "조작: 빈 가격 → 0원 안내")
        pg.fill("#house-price", "-500"); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#tax-base").strip() == "0원", "조작: 음수 가격 → 0원")
        pg.fill("#house-area", ""); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#tax-rate").strip() == "면적 입력" and txt(pg, "#tax-relief").strip() == "—", "조작: 빈 면적 → 안내")
        pg.click("#reset"); pg.wait_for_timeout(250)
        rep.check(pg.input_value("#house-price") == "50000" and pg.input_value("#house-area") == "84"
                  and pg.input_value("#move-cost") == "350", "조작: 초기화 → 기본값")

        # 조작: 권역 mid
        pg.click('label.opt:has(#rg-mid)'); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#k-monthly").strip() == "80만원" and txt(pg, "#k-allow").strip() == "1,920만원"
                  and txt(pg, "#k-total").strip() == "2,270만원", "조작: 강원·충북·대전·세종 → 월 80만·1,920만·2,270만",
                  f"{txt(pg, '#k-monthly')} {txt(pg, '#k-allow')} {txt(pg, '#k-total')}")
        rep.check("강원·충북·대전·세종" in txt(pg, "#v-chips") and "240만원" in txt(pg, "#bars"), "조작: mid 칩·원거리 240만")
        # 조작: other → 보수적 0 + 안내
        pg.click('label.opt:has(#rg-other)'); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#k-monthly").strip() == "70만원" and txt(pg, "#k-allow").strip() == "1,680만원"
                  and txt(pg, "#k-total").strip() == "2,030만원", "조작: 그 밖 → 월 70만·1,680만·2,030만",
                  f"{txt(pg, '#k-monthly')} {txt(pg, '#k-allow')} {txt(pg, '#k-total')}")
        rep.check("기관 안내 확인" in txt(pg, "#v-sub") and "0원으로 계산" in txt(pg, "#v-sub"), "조작: 그 밖 → 결과에 기관 안내 확인 안내")
        rep.check(pg.locator('#bars .bar-row[data-key="remote"]').get_attribute("class").find("is-check") >= 0
                  and "기관 안내 확인" in pg.locator('#bars .bar-row[data-key="remote"]').inner_text()
                  and "480만 / 240만" in pg.locator('#bars .bar-row[data-key="remote"]').inner_text(),
                  "조작: 그 밖 → 원거리 행 범위 안내 480만/240만")
        rep.check("기관 안내 확인" in txt(pg, "#fixed-notes") and "480만원" in txt(pg, "#fixed-notes"), "조작: 그 밖 → 고정 고지에 권역 안내")
        rep.check(txt(pg, "#cf-sum-rem").strip() == "0만" and "기관 안내 확인" in txt(pg, "#cf-note"), "조작: 그 밖 → 월별 표 원거리 0·각주 안내")
        # 이사비 400 → 상한 350 + 초과 50
        pg.fill("#move-cost", "400"); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#k-total").strip() == "2,030만원" and "초과 50만원 본인 부담" in txt(pg, "#k-total-s"), "조작: 이사비 400 → 상한 350·초과 50 안내", txt(pg, "#k-total-s"))
        rep.check(pg.locator("#move-hint").get_attribute("class") == "hint warn" and "초과 50만원" in txt(pg, "#move-hint"), "조작: 이사비 초과 경고")
        rep.check("50만원" in txt(pg, "#fixed-notes") and "본인 부담" in txt(pg, "#fixed-notes"), "조작: 고정 고지 초과 부담")
        # 이사비 0 → 총액 = 수당만
        pg.fill("#move-cost", "0"); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#k-total").strip() == "1,680만원" and txt(pg, "#k-ratio").strip() == "약 2.67배", "조작: 이사비 0 → 총액 1,680만·2.67배", txt(pg, "#k-ratio"))
        # 음수·빈값·숫자 아님
        pg.evaluate("document.getElementById('move-cost').value = '-50'; document.getElementById('move-cost').dispatchEvent(new Event('input'))")
        pg.wait_for_timeout(150)
        rep.check(txt(pg, "#k-total").strip() == "1,680만원", "조작: 음수 이사비 → 0 처리")
        pg.evaluate("document.getElementById('move-cost').value = ''; document.getElementById('move-cost').dispatchEvent(new Event('input'))")
        pg.wait_for_timeout(150)
        rep.check(txt(pg, "#k-total").strip() == "1,680만원", "조작: 빈 이사비 → 0 처리")
        # 라디오 other + none
        pg.click('label.opt:has(#rg-far)'); pg.click('label.opt:has(#mv-none)'); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#k-monthly").strip() == "40만원" and txt(pg, "#k-allow").strip() == "960만원", "조작: 조기 아님 → 월 40만·960만", txt(pg, "#k-monthly"))
        rep.check(txt(pg, "#bars").count("0만원") >= 1 and "조기 이전 아님" in txt(pg, "#fixed-notes"), "조작: 조기 아님 → 0원·고지")
        pg.click('label.opt:has(#mv-single)'); pg.wait_for_timeout(200)
        rep.check(txt(pg, "#k-monthly").strip() == "65만원" and txt(pg, "#k-allow").strip() == "1,560만원", "조작: 단독 → 월 65만·1,560만", txt(pg, "#k-monthly"))
        pg.click('.qchip[data-cost="200"]'); pg.wait_for_timeout(200)
        rep.check(pg.input_value("#move-cost") == "200" and txt(pg, "#k-total").strip() == "1,760만원"
                  and pg.get_attribute('.qchip[data-cost="200"]', "aria-pressed") == "true", "조작: 이사비 칩 200 → 총 1,760만")

        # 공유 텍스트
        pg.click("#reset"); pg.wait_for_timeout(200)
        share = pg.evaluate("window.RelocateBenefit.shareText()")
        rep.check("이전수당 계산 결과" in share and "2,510만원" in share and "약 3.98배" in share and "확인일 2026-12-25" in share
                  and "특별공급" in share and "전라·경상·제주" in share, "공유: 요약 텍스트", share[:120].replace("\n", " / "))

        # 체크리스트
        rep.check(txt(pg, "#cl-count").strip() == "0 / 8 완료", "체크리스트: 초기 0/8")
        pg.click("#cl1"); pg.click("#cl3"); pg.wait_for_timeout(150)
        rep.check(txt(pg, "#cl-count").strip() == "2 / 8 완료", "체크리스트: 2/8", txt(pg, "#cl-count"))
        saved = pg.evaluate("localStorage.getItem('relocate_benefit_check_v1')")
        rep.check(saved is not None and '"1":true' in saved and '"3":true' in saved, "체크리스트: localStorage 저장", str(saved))
        pg.reload(wait_until="load"); pg.wait_for_timeout(700)
        rep.check(txt(pg, "#cl-count").strip() == "2 / 8 완료" and pg.is_checked("#cl1") and pg.is_checked("#cl3"), "체크리스트: 새로고침 후 유지")
        pg.click("#cl-reset"); pg.wait_for_timeout(150)
        rep.check(txt(pg, "#cl-count").strip() == "0 / 8 완료" and not pg.is_checked("#cl1"), "체크리스트: 비우기")

        # 인쇄 PDF
        pg.click("#print-btn") if False else None
        pg.evaluate("document.getElementById('tax-box').open = true; document.getElementById('cash-box').open = true")
        pdf = pg.pdf(format="A4", print_background=True, prefer_css_page_size=True)
        rep.check(pdf[:5] == b"%PDF-" and len(pdf) > 30000, "인쇄: A4 PDF 생성", str(len(pdf)))
        (SHOTS / "print_local.pdf").write_bytes(pdf)

        # 링크 점검(비어 있지 않고 http/https)
        hrefs = pg.evaluate("[...document.querySelectorAll('a[href]')].map(a=>a.getAttribute('href'))")
        bad_links = [h for h in hrefs if not (h.startswith("http") or h.startswith("#") or h == "./")]
        rep.check(not bad_links, "링크: 상대·빈 링크 없음", str(bad_links[:3]))
        imgs = pg.evaluate("[...document.images].map(i=>i.complete && i.naturalWidth>0)")
        rep.check(all(imgs), "이미지: 전부 로드", str(imgs))
        ctx.close()

        # ── 폭 검사 ──
        widths = [320, 360, 390, 412, 768, 1280, 1440]
        for w in widths:
            c = b.new_context(viewport={"width": w, "height": 844 if w < 700 else 900}, device_scale_factor=1,
                              locale="ko-KR", is_mobile=w < 700, has_touch=w < 700)
            q = c.new_page()
            e2 = []
            q.on("console", lambda m: e2.append(m.text) if m.type == "error" else None)
            q.on("pageerror", lambda e: e2.append(str(e)))
            goto_retry(q, base, wait_until="load")
            q.wait_for_timeout(700)
            sw = q.evaluate("document.documentElement.scrollWidth")
            rep.check(sw <= w, f"폭 {w}: 가로 스크롤 0 (scrollWidth {sw})")
            rep.check(not e2, f"폭 {w}: 콘솔 오류 0", str(e2[:2]))
            if w <= 412:
                # 내부 스크롤 컨테이너 밖으로 넘치는 요소 0, 칩 말줄임 0
                over = q.evaluate("""(w) => {
                  const allow = el => el.closest('.tbl-wrap,.sources-wrap,.cmp-wrap,.status-wrap,.toast');
                  const out = [];
                  for (const el of document.querySelectorAll('main *, footer *, header *')) {
                    const r = el.getBoundingClientRect();
                    if (r.width === 0 || r.height === 0) continue;
                    if (allow(el)) continue;
                    if (el.closest('.hero-art') || el.closest('.pf-mate')) continue;
                    if (r.right > w + 1.5 || r.left < -1.5) out.push(el.className + ':' + Math.round(r.left) + '..' + Math.round(r.right));
                  }
                  return out.slice(0, 5);
                }""", w)
                rep.check(not over, f"폭 {w}: 넘침 요소 0", str(over))
            ell = q.evaluate("""() => [...document.querySelectorAll('.pf-txt b, .pf-txt i')].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)""")
            rep.check(not ell, f"폭 {w}: 패밀리 칩 말줄임 0", str(ell[:4]))
            tiles = q.evaluate("document.querySelectorAll('.pf-tool').length")
            rep.check(tiles == 23, f"폭 {w}: 패밀리 칩 23개 렌더", str(tiles))
            if w in (320, 390, 1280, 1440):
                q.screenshot(path=str(SHOTS / f"verify_{w}_top.png"))
            c.close()

        # ── 다크모드 ──
        c = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, locale="ko-KR",
                          color_scheme="dark", is_mobile=True, has_touch=True)
        q = c.new_page()
        e3 = []
        q.on("console", lambda m: e3.append(m.text) if m.type == "error" else None)
        q.on("pageerror", lambda e: e3.append(str(e)))
        goto_retry(q, base, wait_until="load")
        q.wait_for_timeout(700)
        bg = q.evaluate("getComputedStyle(document.body).backgroundColor")
        rep.check(bg == "rgb(244, 242, 236)", "다크모드: 강제 다크 방어 — 캔버스 유지", bg)
        panel_bg = q.evaluate("getComputedStyle(document.querySelector('.panel')).backgroundColor")
        rep.check(panel_bg == "rgb(255, 255, 255)", "다크모드: 카드 흰 배경 유지", panel_bg)
        col = q.evaluate("getComputedStyle(document.querySelector('.tier-p')).color")
        rep.check(col == "rgb(63, 80, 73)", "다크모드: 본문 글자색 유지", col)
        rep.check(not e3, "다크모드: 콘솔 오류 0", str(e3[:2]))
        q.screenshot(path=str(SHOTS / "verify_390_dark.png"))
        c.close()
        b.close()


def live_checks(url: str, rep: Report):
    """라이브 자산·헤더·SEO 점검 (HTTP)."""
    for path in ("", "index.html", "manifest.webmanifest", "robots.txt", "sitemap.xml", "assets/favicon.svg",
                 "assets/og.png", "assets/icon-192.png", "assets/icon-512.png", "assets/apple-touch-icon.png"):
        u = url + path
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 verify"})
            with urllib.request.urlopen(req, timeout=30) as r:
                code = r.status
                body = r.read()
            rep.check(code == 200 and len(body) > 20, f"라이브: {path or '/'} 200", str(code))
            if path in ("robots.txt",):
                rep.check(SITE_URL.encode() in body, "라이브: robots SITE_URL")
            if path == "sitemap.xml":
                rep.check(SITE_URL.encode() in body, "라이브: sitemap SITE_URL")
            if path == "":
                rep.check(f'<link rel="canonical" href="{url}">'.encode() in body, "라이브: canonical = URL")
        except Exception as e:  # noqa: BLE001
            rep.check(False, f"라이브: {path or '/'} 200", str(e))


def main() -> int:
    live = "--live" in sys.argv
    base = LIVE
    if live:
        idx = sys.argv.index("--live")
        if len(sys.argv) > idx + 1 and sys.argv[idx + 1].startswith("http"):
            base = sys.argv[idx + 1]
    rep = Report()
    if live:
        rep.check(re.search(r"^https://", base) is not None, "라이브: HTTPS")
        if not base.endswith("/"):
            base += "/"
        html = urllib.request.urlopen(urllib.request.Request(base, headers={"User-Agent": "Mozilla/5.0 verify"}), timeout=30).read().decode("utf-8")
        rep.check(len(html) > 100000, "라이브: HTML 수신", str(len(html)))
        rep.check(base.rstrip("/") + "/" in html or base in html, "라이브: HTML에 자기 URL 포함")
    else:
        srv = serve()
        base = f"http://127.0.0.1:{PORT}/index.html"
        html = (ROOT / "index.html").read_text(encoding="utf-8")

    static_checks(html, rep)
    if live:
        live_checks(base, rep)
    browser_checks(base, rep, live)
    if not live and "srv" in locals():
        srv.shutdown()

    print(f"[{'LIVE' if live else 'LOCAL'}] PASS {rep.passed} / FAIL {len(rep.failed)} — {base}")
    for f in rep.failed:
        print("  FAIL:", f)
    return 0 if not rep.failed else 1


if __name__ == "__main__":
    sys.exit(main())
