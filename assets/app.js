/* 이전수당 RELOCATE BENEFIT — 계산 엔진 + 렌더
   2026-12-23 국토교통부 「제2차 공공기관 지방이전 계획」 기준 · 확인일 2026-12-25 */
(function () {
  'use strict';

  var D = {
    MIG: 20,                       // 이주수당 월 20만원
    EARLY: { family: 50, single: 25, none: 0 },   // 조기이전수당 월(만원)
    REMOTE: { far: 20, mid: 10, other: 0 },       // 원거리 이전수당 월(만원)
    MONTHS: 24,
    MOVE_CAP: 350,                 // 이사비 실비 최대 350만원
    FIRST_WAVE: 630,               // 1차 이전 최대 630만원
    MIN_TAX: 2000000,              // 최소납부세제 기준: 취득세 200만원
    MIN_RATE: 0.85,                // 200만원 초과 면제 → 85% 감면율
    AREA_LABEL: {
      far: '전라·경상·제주',
      mid: '강원·충북·대전·세종',
      other: '그 밖(충남·경북·울산·부산·대구·경남)'
    },
    MOVE_LABEL: {
      family: '조기 · 가족과 함께',
      single: '조기 · 단독 이전',
      none: '조기 이전 아님'
    },
    CONFIRM_DATE: '2026-12-25'
  };

  function num(v) {
    if (v === '' || v === null || typeof v === 'undefined') return 0;
    var n = Number(v);
    return Number.isFinite(n) ? n : 0;
  }
  function pick(obj, key, fallback) {
    return Object.prototype.hasOwnProperty.call(obj, key) ? key : fallback;
  }

  /* ── 수당 계산 ─────────────────────────── */
  function calc(region, move, movingCost) {
    region = pick(D.REMOTE, region, 'far');
    move = pick(D.EARLY, move, 'family');
    var mig = D.MIG, early = D.EARLY[move], remote = D.REMOTE[region];
    var monthlyTotal = mig + early + remote;
    var allowTotal = monthlyTotal * D.MONTHS;
    var costIn = Math.max(0, num(movingCost));
    var moving = Math.min(costIn, D.MOVE_CAP);
    var over = Math.max(0, costIn - D.MOVE_CAP);
    var total = allowTotal + moving;
    var ratio = total / D.FIRST_WAVE;
    return {
      region: region, move: move, months: D.MONTHS,
      mig: mig, early: early, remote: remote,
      monthlyTotal: monthlyTotal,
      migTotal: mig * D.MONTHS, earlyTotal: early * D.MONTHS, remoteTotal: remote * D.MONTHS,
      allowTotal: allowTotal,
      moveCostIn: costIn, moving: moving, over: over,
      total: total,
      diff: total - D.FIRST_WAVE,
      ratio: ratio,
      otherCheck: region === 'other'
    };
  }

  /* ── 취득세 감면(간이 추정) ─────────────── */
  function acqRate(priceManwon) {
    // 지방세법 제11조 1주택 유상취득
    if (priceManwon <= 0) return 0;
    if (priceManwon <= 60000) return 0.01;
    if (priceManwon <= 90000) {
      var pct = Math.round((priceManwon / 10000 * 2 / 3 - 3) * 10000) / 10000; // 소수 넷째 자리
      return pct / 100;
    }
    return 0.03;
  }
  function acq(priceManwon, area) {
    var price = Math.max(0, num(priceManwon));
    var a = Math.max(0, num(area));
    var rate = acqRate(price);
    var baseTax = Math.round(price * 10000 * rate);
    var areaRate = 0;
    if (a > 0 && a <= 85) areaRate = 1;
    else if (a > 85 && a <= 102) areaRate = 0.75;
    else if (a > 102 && a <= 135) areaRate = 0.625;
    var appliedRate = areaRate, capped = false;
    if (areaRate === 1 && baseTax > D.MIN_TAX) { appliedRate = D.MIN_RATE; capped = true; }
    var relief = Math.round(baseTax * appliedRate);
    return {
      price: price, area: a, rate: rate, baseTax: baseTax,
      areaRate: areaRate, appliedRate: appliedRate, capped: capped,
      relief: relief, payable: baseTax - relief
    };
  }

  /* ── 포맷 ──────────────────────────────── */
  function fmtMan(n) {
    var r = Math.round(n * 100) / 100;
    return r.toLocaleString('ko-KR', { maximumFractionDigits: 2 }) + '만원';
  }
  function fmtWon(n) {
    return Math.round(n).toLocaleString('ko-KR') + '원';
  }
  function wonShort(n) {
    var man = n / 10000;
    var s = (Math.round(man * 100) / 100).toLocaleString('ko-KR', { maximumFractionDigits: 2 });
    return s + '만원';
  }
  function pct(r) {
    var p = r * 100;
    return (Math.round(p * 100) / 100).toLocaleString('ko-KR', { maximumFractionDigits: 2 }) + '%';
  }
  function ratioText(r) {
    return (Math.round(r * 100) / 100).toFixed(2) + '배';
  }

  function $(id) { return document.getElementById(id); }
  function setHTML(el, html) { if (el) el.innerHTML = html; }
  function setText(el, txt) { if (el) el.textContent = txt; }

  function radioVal(name, fallback) {
    var el = document.querySelector('input[name="' + name + '"]:checked');
    return el ? el.value : fallback;
  }

  /* ── 상태 ──────────────────────────────── */
  function state() {
    return {
      region: radioVal('region', 'far'),
      move: radioVal('move', 'family'),
      moveCost: $('move-cost') ? $('move-cost').value : '350',
      housePrice: $('house-price') ? $('house-price').value : '50000',
      houseArea: $('house-area') ? $('house-area').value : '84'
    };
  }

  /* ── 결과 렌더 ─────────────────────────── */
  function render() {
    var st = state();
    var r = calc(st.region, st.move, st.moveCost);

    /* verdict */
    setHTML($('v-main'), '총 <em>' + fmtMan(r.total) + '</em>');
    var sub = '월 수당 <b>' + fmtMan(r.monthlyTotal) + '</b> × 24개월 = <b>' + fmtMan(r.allowTotal) + '</b> + 이사비 <b>' + fmtMan(r.moving) + '</b>';
    sub += ' · 1차 630만원 대비 <b>약 ' + ratioText(r.ratio) + '</b>';
    if (r.otherCheck) sub += '<br>원거리수당은 발표문에 권역이 없어 0원으로 계산했어요 — 해당하면 월 20만(+480만) 또는 월 10만(+240만)이 더해질 수 있어요(기관 안내 확인).';
    setHTML($('v-sub'), sub);
    var chips = [
      '월 수당 ' + fmtMan(r.monthlyTotal),
      '24개월 ' + fmtMan(r.allowTotal),
      '이사비 ' + fmtMan(r.moving),
      '1차 대비 약 ' + ratioText(r.ratio),
      D.AREA_LABEL[r.region]
    ];
    setHTML($('v-chips'), chips.map(function (c) { return '<span>' + c + '</span>'; }).join(''));

    /* KPI */
    setText($('k-monthly'), fmtMan(r.monthlyTotal));
    setText($('k-monthly-s'), '이주 ' + r.mig + ' + 조기 ' + r.early + ' + 원거리 ' + r.remote + ' (만원/월)');
    setText($('k-allow'), fmtMan(r.allowTotal));
    setText($('k-allow-s'), fmtMan(r.monthlyTotal) + ' × 24개월');
    setText($('k-total'), fmtMan(r.total));
    setText($('k-total-s'), '수당 ' + fmtMan(r.allowTotal) + ' + 이사비 ' + fmtMan(r.moving) + (r.over > 0 ? ' · 초과 ' + fmtMan(r.over) + ' 본인 부담' : ''));
    setText($('k-ratio'), '약 ' + ratioText(r.ratio));
    setText($('k-ratio-s'), '1차 630만원 → ' + fmtMan(r.total) + ' (' + (r.diff >= 0 ? '+' : '') + fmtMan(r.diff) + ')');

    /* breakdown bars */
    var maxV = 1200;
    var rows = [
      { key: 'mig', label: '이주수당', sub: '월 ' + r.mig + '만', v: r.migTotal, cls: 'b-mig', unit: '24개월' },
      { key: 'early', label: '조기이전수당', sub: '월 ' + r.early + '만', v: r.earlyTotal, cls: 'b-early', unit: '24개월', off: r.early === 0 },
      { key: 'remote', label: '원거리수당', sub: '월 ' + r.remote + '만', v: r.remoteTotal, cls: 'b-remote', unit: '24개월', off: r.remote === 0, check: r.otherCheck },
      { key: 'move', label: '이사비 실비', sub: '1회', v: r.moving, cls: 'b-move', unit: '상한 350만' }
    ];
    var html = rows.map(function (x) {
      var w = Math.max(0, Math.min(100, x.v / maxV * 100));
      var cls = 'bar-row' + (x.off ? ' is-off' : '') + (x.check ? ' is-check' : '');
      var val, em;
      if (x.check) {
        val = '기관 안내 확인';
        em = '해당 시 480만 / 240만';
      } else {
        val = fmtMan(x.v);
        em = x.unit + (x.key === 'move' && r.over > 0 ? ' · 초과 ' + fmtMan(r.over) + ' 부담' : '');
      }
      return '<div class="' + cls + '" data-key="' + x.key + '">' +
        '<span class="bl">' + x.label + '<i>' + x.sub + '</i></span>' +
        '<span class="bar-track"><i class="' + x.cls + '" style="width:' + w.toFixed(1) + '%"></i></span>' +
        '<span class="bv">' + val + '<em>' + em + '</em></span></div>';
    }).join('');
    setHTML($('bars'), html);

    /* fixed notes */
    var notes = [];
    notes.push('<b>‘조기’ 기준 시점</b>은 기관별 이전계획(2027년 상반기 확정 예정)에 따라 정해져요 — 소속 기관 공지 확인.');
    if (r.otherCheck) notes.push('<b>그 밖(충남·경북·울산·부산·대구·경남)</b>은 원거리수당 권역이 발표문에 없어 0원으로 계산했어요. 해당되면 월 20만이면 480만원, 월 10만이면 240만원이 더해져요 — 기관 안내 확인.');
    if (r.over > 0) notes.push('이사비 입력 ' + fmtMan(r.moveCostIn) + ' 중 <b>350만원까지만</b> 지원되고, 초과 ' + fmtMan(r.over) + '은 본인 부담이에요.');
    if (r.move === 'none') notes.push('‘조기 이전 아님’을 골라 <b>조기이전수당은 0원</b>이에요. 조기 이전·가족 동반 여부는 기관 공지로 확인하세요.');
    notes.push('<b>아파트 특별공급(특공)</b>은 이번 대책에서 제외됐어요.');
    notes.push('지급 시점·신청 창구는 <b>소속 기관 인사·총무 공지</b>가 기준이에요. 임차 청사 기관은 2027년 하반기 즉시 이전을 준비 중이에요.');
    notes.push('국토교통부·소속 기관 공식 서비스가 아닌 <b>참고용 계산</b>이에요.');
    setHTML($('fixed-notes'), notes.map(function (n) { return '<li>' + n + '</li>'; }).join(''));

    /* 이사비 힌트 */
    var hint = $('move-hint');
    if (r.over > 0) {
      hint.className = 'hint warn';
      hint.innerHTML = '입력한 ' + fmtMan(r.moveCostIn) + ' 중 지원 상한은 <b>350만원</b>이에요. 초과 <b>' + fmtMan(r.over) + '</b>은 본인 부담으로 계산했어요.';
    } else {
      hint.className = 'hint';
      hint.innerHTML = '이사비는 실비 기준 <b>최대 350만원</b>이에요(1차 이전 150만원에서 200만원 증가).';
    }

    /* 월별 표 */
    renderCash(r);
    /* 취득세 */
    renderTax(st.housePrice, st.houseArea);
    return r;
  }

  function renderCash(r) {
    var body = $('cf-body');
    if (!body) return;
    var rows = '';
    for (var i = 1; i <= r.months; i++) {
      rows += '<tr><td>' + i + '개월</td><td>' + r.mig + '만</td><td>' + r.early + '만</td><td>' + r.remote + '만</td><td>' + (r.monthlyTotal * i).toLocaleString('ko-KR') + '만</td></tr>';
    }
    body.innerHTML = rows;
    setText($('cf-cap'), '월 합계 ' + r.monthlyTotal + '만원 × 24개월 · 금액 단위 만원 · 이사비는 별도 1회(실비)');
    setText($('cf-sum-mig'), r.migTotal.toLocaleString('ko-KR') + '만');
    setText($('cf-sum-early'), r.earlyTotal.toLocaleString('ko-KR') + '만');
    setText($('cf-sum-rem'), r.remoteTotal.toLocaleString('ko-KR') + '만');
    setText($('cf-sum-all'), r.allowTotal.toLocaleString('ko-KR') + '만');
    var note = '이사비 ' + fmtMan(r.moving) + '은 1회 별도 지급(실비)이라 표에 넣지 않았어요. 합계 ' + fmtMan(r.allowTotal) + ' + 이사비 ' + fmtMan(r.moving) + ' = <b>' + fmtMan(r.total) + '</b>.';
    if (r.otherCheck) note += ' 원거리수당은 ‘기관 안내 확인’으로 0원 처리했어요(해당 시 월 20만이면 +480만, 월 10만이면 +240만).';
    setHTML($('cf-note'), note);
  }

  function renderTax(priceIn, areaIn) {
    if (!$('tax-base')) return;
    var t = acq(priceIn, areaIn);
    setText($('tax-base'), fmtWon(t.baseTax));
    if (t.price <= 0) {
      setText($('tax-base-s'), '주택 가격을 입력하세요.');
    } else {
      var rl;
      if (t.price <= 60000) rl = '6억원 이하 1%';
      else if (t.price <= 90000) rl = '6억 초과 9억 이하 ' + pct(t.rate) + ' (가액×2/3−3)';
      else rl = '9억원 초과 3%';
      setText($('tax-base-s'), fmtMan(t.price) + ' × ' + rl + ' · 1주택 간이');
    }
    if (t.area <= 0) {
      setText($('tax-rate'), '면적 입력');
      setText($('tax-rate-s'), '전용면적을 입력하면 감면율이 나와요.');
      setText($('tax-relief'), '—');
      setText($('tax-relief-s'), '');
      setText($('tax-pay'), '—');
      setText($('tax-pay-s'), '');
      return;
    }
    var areaTxt;
    if (t.areaRate === 1) areaTxt = '85㎡ 이하 — 면제';
    else if (t.areaRate === 0.75) areaTxt = '85㎡ 초과 102㎡ 이하 — 75%';
    else if (t.areaRate === 0.625) areaTxt = '102㎡ 초과 135㎡ 이하 — 62.5%';
    else areaTxt = '135㎡ 초과 — 해당 없음';
    setText($('tax-rate'), pct(t.areaRate) + (t.capped ? ' → ' + pct(t.appliedRate) : ''));
    setText($('tax-rate-s'), '면적 ' + (Math.round(t.area * 100) / 100).toLocaleString('ko-KR') + '㎡ · ' + areaTxt +
      (t.capped ? ' · 산출 취득세 200만원 초과 → 최소납부세제 85% 적용' : ''));
    setText($('tax-relief'), fmtWon(t.relief));
    setText($('tax-relief-s'), t.baseTax <= 0 ? '가격을 입력하면 계산돼요.' : ('산출 ' + wonShort(t.baseTax) + '의 ' + pct(t.appliedRate) + (t.relief > 0 ? ' (' + wonShort(t.relief) + ')' : '')));
    setText($('tax-pay'), fmtWon(t.payable));
    setText($('tax-pay-s'), t.areaRate === 0 ? '감면 대상 면적이 아니에요.' : '지방교육세·농어촌특별세 등 부가세목은 별도예요.');
    return t;
  }

  /* ── 요약 텍스트 · 복사 ────────────────── */
  function shareText() {
    var st = state();
    var r = calc(st.region, st.move, st.moveCost);
    var t = acq(st.housePrice, st.houseArea);
    var lines = [
      '[이전수당 계산 결과] 제2차 공공기관 지방이전 정착지원 (2026-12-23 국토교통부 발표 · 확인일 2026-12-25)',
      '· 이전 권역: ' + D.AREA_LABEL[r.region] + ' (원거리 월 ' + r.remote + '만' + (r.otherCheck ? ' · 기관 안내 확인, 보수적 0원' : '') + ')',
      '· 이사 형태: ' + D.MOVE_LABEL[r.move] + ' (조기 월 ' + r.early + '만)',
      '· 이사비 실비: ' + fmtMan(r.moveCostIn) + ' → 지원 ' + fmtMan(r.moving) + (r.over > 0 ? ' (초과 ' + fmtMan(r.over) + ' 본인 부담)' : ''),
      '→ 월 수당 ' + fmtMan(r.monthlyTotal) + ' · 24개월 ' + fmtMan(r.allowTotal) + ' · 이사비 포함 ' + fmtMan(r.total) + ' (1차 630만원 대비 약 ' + ratioText(r.ratio) + ')',
      '   이주 ' + fmtMan(r.migTotal) + ' + 조기 ' + fmtMan(r.earlyTotal) + ' + 원거리 ' + fmtMan(r.remoteTotal) + ' + 이사비 ' + fmtMan(r.moving)
    ];
    if (t.area > 0 && t.price > 0) {
      lines.push('· 취득세 감면(간이): ' + fmtMan(t.price) + ' · 전용 ' + (Math.round(t.area * 100) / 100) + '㎡ → 면적 감면율 ' + pct(t.areaRate) + (t.capped ? ' → 최소납부세제 85%' : '') + ' · 예상 감면 ' + fmtWon(t.relief) + ' (산출 ' + fmtWon(t.baseTax) + ')');
    }
    lines.push('※ 조기 기준 시점·원거리 세부 권역·지급 시점은 소속 기관 공지 확인. 아파트 특별공급 제외. 참고용 계산입니다.');
    return lines.join('\n');
  }

  var toastTimer = null;
  function toast(msg) {
    var el = $('toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove('show'); }, 2400);
  }
  function copyText(txt) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(txt).then(function () { toast('결과 요약을 복사했어요'); }, function () { fallbackCopy(txt); });
    }
    fallbackCopy(txt);
    return Promise.resolve();
  }
  function fallbackCopy(txt) {
    var ta = document.createElement('textarea');
    ta.value = txt; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.left = '-9999px';
    document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); toast('결과 요약을 복사했어요'); } catch (e) { toast('복사가 안 돼요 — 길게 눌러 복사해 주세요'); }
    document.body.removeChild(ta);
  }

  /* ── 체크리스트 ────────────────────────── */
  var CL_KEY = 'relocate_benefit_check_v1';
  function clLoad() {
    try { return JSON.parse(localStorage.getItem(CL_KEY) || '{}') || {}; } catch (e) { return {}; }
  }
  function clSave(obj) {
    try { localStorage.setItem(CL_KEY, JSON.stringify(obj)); } catch (e) { /* 저장 불가 무시 */ }
  }
  function clSync() {
    var n = 0;
    for (var i = 1; i <= 8; i++) { if ($('cl' + i) && $('cl' + i).checked) n++; }
    if ($('cl-count')) $('cl-count').textContent = n + ' / 8 완료';
    if ($('cl-bar-i')) $('cl-bar-i').style.width = (n / 8 * 100) + '%';
  }
  function initChecklist() {
    var saved = clLoad();
    for (var i = 1; i <= 8; i++) {
      (function (k) {
        var el = $('cl' + k);
        if (!el) return;
        el.checked = !!saved[k];
        el.addEventListener('change', function () {
          var o = clLoad(); o[k] = el.checked; clSave(o); clSync();
        });
      })(i);
    }
    if ($('cl-reset')) $('cl-reset').addEventListener('click', function () {
      for (var k = 1; k <= 8; k++) { if ($('cl' + k)) $('cl' + k).checked = false; }
      clSave({}); clSync();
    });
    clSync();
  }

  /* ── 초기화 · 이벤트 ───────────────────── */
  function chipSync() {
    var cost = String(num($('move-cost').value) === 0 && $('move-cost').value !== '0' ? '' : num($('move-cost').value));
    document.querySelectorAll('.qchip[data-cost]').forEach(function (b) {
      b.setAttribute('aria-pressed', b.dataset.cost === cost ? 'true' : 'false');
    });
    var price = String(num($('house-price').value));
    document.querySelectorAll('.qchip[data-price]').forEach(function (b) {
      b.setAttribute('aria-pressed', b.dataset.price === price ? 'true' : 'false');
    });
    var areaRaw = $('house-area').value;
    var area = String(num(areaRaw));
    document.querySelectorAll('.qchip[data-area]').forEach(function (b) {
      b.setAttribute('aria-pressed', (areaRaw !== '' && b.dataset.area === area) ? 'true' : 'false');
    });
  }

  function setRadio(name, val) {
    var el = document.querySelector('input[name="' + name + '"][value="' + val + '"]');
    if (el) el.checked = true;
  }

  function init() {
    document.querySelectorAll('input[name="region"], input[name="move"]').forEach(function (el) {
      el.addEventListener('change', function () { render(); });
    });
    ['move-cost', 'house-price', 'house-area'].forEach(function (id) {
      var el = $(id);
      if (el) el.addEventListener('input', function () { chipSync(); render(); });
    });
    document.querySelectorAll('.qchip[data-cost]').forEach(function (b) {
      b.addEventListener('click', function () { $('move-cost').value = b.dataset.cost; chipSync(); render(); });
    });
    document.querySelectorAll('.qchip[data-price]').forEach(function (b) {
      b.addEventListener('click', function () { $('house-price').value = b.dataset.price; chipSync(); render(); });
    });
    document.querySelectorAll('.qchip[data-area]').forEach(function (b) {
      b.addEventListener('click', function () { $('house-area').value = b.dataset.area; chipSync(); render(); });
    });
    if ($('reset')) $('reset').addEventListener('click', function () {
      setRadio('region', 'far'); setRadio('move', 'family');
      $('move-cost').value = '350';
      $('house-price').value = '50000'; $('house-area').value = '84';
      chipSync(); render();
    });
    if ($('share-btn')) $('share-btn').addEventListener('click', function () { copyText(shareText()); });
    if ($('share-btn2')) $('share-btn2').addEventListener('click', function () { copyText(shareText()); });
    if ($('print-btn')) $('print-btn').addEventListener('click', function () {
      var tb = $('tax-box'), cb = $('cash-box');
      if (tb) tb.open = true;
      if (cb) cb.open = true;
      window.print();
    });
    if ($('print-btn2')) $('print-btn2').addEventListener('click', function () {
      var tb = $('tax-box'), cb = $('cash-box');
      if (tb) tb.open = true;
      if (cb) cb.open = true;
      window.print();
    });
    var pd = $('print-date');
    if (pd) pd.textContent = new Date().toLocaleDateString('ko-KR');
    initChecklist();
    chipSync();
    render();
  }

  window.RelocateBenefit = {
    D: D, calc: calc, acq: acq, acqRate: acqRate, state: state, render: render,
    shareText: shareText, fmtMan: fmtMan, fmtWon: fmtWon
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
