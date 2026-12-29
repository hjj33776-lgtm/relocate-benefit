#!/usr/bin/env python3
"""이전수당(RELOCATE BENEFIT) 빌드 — index.src.html + assets + 공방 공통 레이어 → index.html.

사용: python3 work/venture/relocate_benefit/build.py
"""
from __future__ import annotations

import datetime
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
import pf_mate as M  # noqa: E402
from brand_marks import mark  # noqa: E402

# 커스텀 도메인(move.pickteller.com) — 카페24 CNAME + GitHub Pages custom domain + Enforce HTTPS.
SITE_URL = "https://move.pickteller.com/"
HERE = "relocate"

# 딸깍공방 패밀리 바 24칩(기존 20개 도구 + 이전수당 + 임플란트 문턱 + AI 성장권 판정기 + 허브).
TOOLS = [
    ("tax", "환급시계", "tax", "TAXCLOCK"),
    ("forms", "서식자판기", "forms", "FORMS"),
    ("quote", "견적방패", "quote", "QUOTE SHIELD"),
    ("payout", "정산저울", "payout", "PAYOUT SCALE"),
    ("seller", "팔면얼마", "seller", "SELLER FEE"),
    ("homeshop", "진짜총액", "homeshop", "REAL PRICE"),
    ("care", "효도영수증", "care", "CARE BENEFIT"),
    ("stay", "요양갈림길", "stay", "CARE FORK"),
    ("pension", "연금 출발선", "pension", "PENSION START"),
    ("chairstack", "ChairStack", "chairstack", "DENTAL STACK"),
    ("lens", "혜택돋보기", "benefit", "BENEFIT LENS"),
    ("saju", "팔자나침반", "saju", "PALJA COMPASS"),
    ("vitals", "건강계기판", "vitals", "VITALS GAUGE"),
    ("imo", "이모딱지", "imo", "IMO DDAKJI"),
    ("exit", "퇴사나침반", "exit", "EXIT COMPASS"),
    ("lighthouse", "간병등대", "lighthouse", "CARE LIGHTHOUSE"),
    ("jeonse", "전세문턱", "jeonse", "JEONSE THRESHOLD"),
    ("customs", "직구통관체크", "customs", "CUSTOMS PASS"),
    ("rental", "보편문턱", "rental", "RENTAL THRESHOLD"),
    ("alba", "알바보험돋보기", "alba", "ALBA INSURANCE"),
    ("relocate", "이전수당", "move", "RELOCATE BENEFIT"),
    ("implant", "임플란트 문턱", "implant", "IMPLANT GATE"),
    ("aipass", "AI 성장권 판정기", "aipass", "AI GROWTH PASS"),
    ("hub", "딸깍공방", "pickteller.com", "PICKTELLER LAB"),
]

MATE_LINE = ("이전 권역·이사 형태·이사비 <b>세 개</b>만 넣으면 이주·조기·원거리 수당의 24개월 누적과 "
             "이사비 350만원 상한, 1차 이전(630만원) 대비 배수, 지방 취득세 감면까지 한 번에 계산해 드려요!")
MATE_NOTE = ("2026-12-25 확인 — 금액은 2026-12-23 국토교통부 「제2차 공공기관 지방이전 계획」 발표 기준이에요. "
             "조기 이전의 기준 시점과 원거리수당 세부 권역(충남·경북·울산·부산·대구·경남)은 아직 공표되지 않아 "
             "<b>기관 안내 확인</b>으로 표시했어요. 아파트 특별공급은 이번 대책에서 빠졌어요.")
MATE_WORDS = [
    ("이주수당", "지방으로 이주하는 공공기관 종사자에게 <b>월 20만원씩 2년(24개월, 480만원)</b> 지급하는 수당. 1차 이전과 같은 금액이에요."),
    ("조기이전수당", "조기에 이전하는 직원에게 새로 주는 수당. <b>가족 동반 월 50만원, 단독 월 25만원</b>을 2년간 지급해요. ‘조기’ 기준 시점은 기관별 이전계획에 따라 정해져요."),
    ("원거리 이전수당", "이전 지역이 먼 곳이면 더 주는 수당. 발표문은 <b>전라·경상·제주 등 월 20만원, 강원·충북·대전·세종 등 월 10만원</b>을 2년간 지급한다고 적었어요. 충남·경북·울산·부산·대구·경남 등은 명시되지 않았어요."),
    ("이사비 실비", "이사에 실제로 든 비용을 보전해 주는 돈. <b>최대 350만원</b>이고 초과분은 본인이 부담해요. 1차 이전 한도는 150만원이었어요."),
    ("1차 이전 630만원", "보도자료가 비교한 1차 공공기관 지방이전의 최대 지원액(이사비 150만원 + 이주수당 480만원). 2차 최대 2,510만원은 이 값의 약 3.98배예요."),
    ("지방이전 정착지원", "이전 기관 종사자와 가족이 지역에 뿌리내리도록 돈·주거·교육·일자리를 지원하는 대책. 정부는 지원 과제를 1차 38개에서 2차 55개로 늘렸어요."),
    ("취득세", "집을 살 때 내는 지방세. 1주택 유상취득은 6억원 이하 1%, 6억 초과 9억 이하 (가액×2/3−3)%, 9억 초과 3%의 표준세율이에요(지방세법 제11조)."),
    ("최소납부세제", "지방세 감면을 100% 해 주더라도 산출 세액이 <b>취득세는 200만원</b>을 넘으면 감면율을 <b>85%로 제한</b>하는 제도예요(지방세특례제한법 제177조의2). 그래서 85㎡ 이하 면제도 취득세가 200만원을 넘으면 85%만 감면돼요."),
    ("1가구 1주택", "취득일 현재 같은 세대 주민등록표에 기재된 가족으로 구성된 1가구가 국내에 주택 1채만 소유하는 것. 이전공공기관 임직원 취득세 감면의 요건이에요."),
    ("전용면적", "아파트 등 공동주택에서 벽체 두께를 뺀, 세대가 실제로 쓰는 바닥 면적. 취득세 감면은 85㎡·102㎡·135㎡ 선으로 나뉘어요."),
    ("주택 특별공급(특공)", "분양 물량을 특정 대상에게 우선 주는 제도. 정부는 이번 2차 지방이전 대책에서는 이전 기관 종사자 특별공급을 <b>검토하지 않는다</b>고 밝혔어요."),
    ("특화형 임대주택", "이전 종사자 전용으로 보육시설 등을 갖춰 공급하는 임대주택. 혁신도시와 인근 지역에 매입임대 등으로 확보한다는 계획이에요."),
    ("버팀목 전세대출", "무주택 세대가 전세보증금을 빌릴 때 낮은 금리로 쓰도록 돕는 정책 대출. 이전 종사자는 <b>소득요건 완화</b>가 추진돼요."),
    ("상시거주", "주민등록전입신고를 하고 계속 거주하는 것. 취득세 감면을 받으면 취득일부터 3개월 내 전입해 <b>3년 이상</b> 상시거주해야 하고, 어기면 감면세액을 추징해요."),
]


def family_bar(indent: str = "    ") -> str:
    rows = [f'{indent}<nav class="pf-family" aria-label="딸깍공방 무료 도구">']
    for key, name, sub, en in TOOLS:
        if key == HERE:
            rows.append(f'{indent}  <a class="pf-tool is-here" aria-current="page" href="./" title="{name} — 이전수당">')
        elif key == "hub":
            rows.append(f'{indent}  <a class="pf-tool is-hub" target="_blank" rel="noopener" href="https://pickteller.com/" title="딸깍공방 — pickteller.com">')
        else:
            rows.append(f'{indent}  <a class="pf-tool" target="_blank" rel="noopener" href="https://{sub}.pickteller.com/" title="{name} — {sub}.pickteller.com">')
        rows.append(f'{indent}    <span class="pf-mark" aria-hidden="true">{mark(key, 30, suffix="nav")}</span>')
        rows.append(f'{indent}    <span class="pf-txt"><b>{name}</b><i>{en}</i></span>')
        rows.append(f"{indent}  </a>")
    rows.append(f"{indent}</nav>")
    return "\n".join(rows)


def main() -> int:
    src = (ROOT / "index.src.html").read_text(encoding="utf-8")
    css = (ROOT / "assets" / "app.css").read_text(encoding="utf-8")
    js = (ROOT / "assets" / "app.js").read_text(encoding="utf-8")
    mate = M.guide(MATE_LINE, note=MATE_NOTE, c1="#1F7A5C", c2="#F2C879", sfx="js") + "\n" + \
        M.words(MATE_WORDS, sfx="js", c1="#1F7A5C", lead="어려운 용어 14개를 한 줄로 풀었습니다.")
    out = src
    out = out.replace("__SITE_URL__", SITE_URL)
    out = out.replace("__APP_CSS__", css)
    out = out.replace("__PF_MATE_CSS__", M.CSS)
    out = out.replace("__PF_MOTION__", M.MOTION_JS)
    out = out.replace("__APP_JS__", js)
    out = out.replace("<!--PF_MATE-->", '<div class="pf-mate-wrap no-print">\n' + mate + "\n</div>")
    out = out.replace("<!--PF_BRAND_MARK-->", mark(HERE, 34, suffix="hd"))
    out = out.replace("<!--PF_FAMILY-->", family_bar())
    for ph in ("__APP_CSS__", "__APP_JS__", "<!--PF_MATE-->", "<!--PF_FAMILY-->", "<!--PF_BRAND_MARK-->",
               "__PF_MATE_CSS__", "__SITE_URL__"):
        if ph in out:
            raise SystemExit(f"자리표시자 남음: {ph}")
    (ROOT / "index.html").write_text(out, encoding="utf-8")

    # 파비콘은 고유 마크에서 생성(40x40).
    fav = mark(HERE, 40, suffix="fv")
    (ROOT / "assets" / "favicon.svg").write_text(fav, encoding="utf-8")

    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n", encoding="utf-8")
    today = datetime.date.today().isoformat()
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url>\n    <loc>{SITE_URL}</loc>\n    <lastmod>{today}</lastmod>\n'
        '    <changefreq>weekly</changefreq>\n    <priority>1.0</priority>\n  </url>\n</urlset>\n',
        encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")
    (ROOT / "CNAME").write_text("move.pickteller.com\n", encoding="utf-8")

    manifest = (
        '{\n'
        '  "name": "이전수당 — 제2차 공공기관 지방이전 정착지원 계산기",\n'
        '  "short_name": "이전수당",\n'
        '  "description": "이전 권역·이사 형태·이사비 3개만 고르면 이주·조기·원거리 수당의 24개월 누적과 이사비 350만원 상한, 지방 주택 취득세 감면을 계산합니다. 입력값은 서버로 전송되지 않습니다.",\n'
        '  "lang": "ko",\n'
        '  "dir": "ltr",\n'
        '  "start_url": "./",\n'
        '  "scope": "./",\n'
        '  "display": "standalone",\n'
        '  "display_override": ["standalone", "minimal-ui"],\n'
        '  "orientation": "portrait-primary",\n'
        '  "background_color": "#F4F2EC",\n'
        '  "theme_color": "#0B2B22",\n'
        '  "categories": ["finance", "utilities", "lifestyle"],\n'
        '  "icons": [\n'
        '    { "src": "assets/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any" },\n'
        '    { "src": "assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any" },\n'
        '    { "src": "assets/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" },\n'
        '    { "src": "assets/favicon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any" }\n'
        '  ]\n'
        '}\n'
    )
    (ROOT / "manifest.webmanifest").write_text(manifest, encoding="utf-8")
    print(f"index.html {len(out)/1024:.1f}KB · 패밀리 칩 {len(TOOLS)}개 · 용어 {len(MATE_WORDS)}개 · SITE_URL {SITE_URL}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
