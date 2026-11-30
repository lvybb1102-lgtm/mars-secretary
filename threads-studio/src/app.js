/* AI 자동화 스레드 스튜디오 — 앱 로직 (localStorage 저장, 외부 전송 없음) */
(function () {
  'use strict';

  const KEY = 'threads-studio-v1';
  const DAY = 86400000;
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));

  /* ── 날짜 유틸 ──────────────────────── */
  const pad = (n) => String(n).padStart(2, '0');
  function isoDate(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function parseDate(s) { const [y, m, d] = String(s).split('-').map(Number); return new Date(y, (m || 1) - 1, d || 1); }
  const WD = ['일', '월', '화', '수', '목', '금', '토'];
  function todayStr() { return isoDate(new Date()); }
  function fmtDate(s) { const d = s instanceof Date ? s : parseDate(s); return (d.getMonth() + 1) + '/' + d.getDate(); }
  function fmtDateW(s) { const d = s instanceof Date ? s : parseDate(s); return (d.getMonth() + 1) + '/' + d.getDate() + '(' + WD[d.getDay()] + ')'; }
  function dateOfDay(n) { return new Date(parseDate(S.settings.start).getTime() + (n - 1) * DAY); }
  function dayOfDate(s) { return Math.round((parseDate(s) - parseDate(S.settings.start)) / DAY) + 1; }
  function todayDay() { return dayOfDate(todayStr()); }
  function clampDay(n) { return Math.max(1, Math.min(30, n)); }

  /* ── 상태 ───────────────────────────── */
  function defaultState() {
    return {
      v: 1,
      settings: { key: '', model: 'gpt-6-luna', modelCustom: '', thread: '', threadId: '', start: isoDate(new Date(Date.now() - DAY)) },
      profile: {
        handle: '@soowoo814',
        bio: '복사기·프린터 24년, 요즘은 AI로 일하는 법을 실험합니다. 초보도 따라할 수 있게 기록해요.',
        target: 'AI를 처음 시작한 40~60대 자영업자·직장인',
        topics: 'AI 입문, 업무 자동화, 1인 사업',
        tone: '쉽게, 반말 섞인 구어체',
        ban: '대박, 무조건, 완벽한'
      },
      checks: {},
      published: {},
      scheduled: {},
      edits: {},
      history: [],
      reviews: {},
      generated: []
    };
  }
  let S = load();
  function load() {
    try {
      const raw = localStorage.getItem(KEY);
      if (!raw) return seed(defaultState());
      const d = JSON.parse(raw);
      const base = defaultState();
      return Object.assign(base, d, {
        settings: Object.assign(base.settings, d.settings || {}),
        profile: Object.assign(base.profile, d.profile || {})
      });
    } catch (e) { return defaultState(); }
  }
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(S)); }
    catch (e) { toast('저장 공간이 부족합니다'); }
  }
  /* PC 스튜디오에서 넘어온 기록(발행 2편)을 그대로 이어받는다 */
  function seed(st) {
    if (!st.history.length) {
      st.published['d1-am'] = { at: Date.now() - DAY };
      st.published['d1-pm'] = { at: Date.now() - DAY };
      st.history = [
        { id: 'd1-pm', at: new Date(Date.now() - DAY + 75600000).toISOString(), note: 'PC 스튜디오에서 이관' },
        { id: 'd1-am', at: new Date(Date.now() - DAY + 27000000).toISOString(), note: 'PC 스튜디오에서 이관' }
      ];
    }
    return st;
  }

  /* ── 초안 접근 ──────────────────────── */
  function draft(id) { const [d, s] = String(id).slice(1).split('-'); return DRAFTS.find((x) => x.d === Number(d) && x.s === s); }
  function draftOf(day, s) { return DRAFTS.find((x) => x.d === day && x.s === s); }
  function view(id) {
    const base = draft(id) || { t: '', b: '', f: '', kind: '', tags: [], s: 'am', d: 0 };
    const e = S.edits[id] || {};
    return { ...base, t: e.t !== undefined ? e.t : base.t, b: e.b !== undefined ? e.b : base.b, f: e.f !== undefined ? e.f : base.f };
  }
  function postText(v) {
    let b = String(v.b || '').trim();
    if (!b) b = v.t;
    if (b.indexOf('#') === -1) b += '\n#AI입문 #AI자동화';
    return b;
  }
  const isDone = (id) => !!S.published[id];
  const isSched = (id) => !!S.scheduled[id];

  /* ── 달성률 ─────────────────────────── */
  function checksOf(date) { return S.checks[date] || (S.checks[date] = []); }
  function pctOf(date) {
    const on = S.checks[date] || [];
    let post = 0, talk = 0, all = 0;
    CHECKS.forEach((c) => {
      if (on.indexOf(c.id) === -1) return;
      all += c.w;
      if (c.group === 'post') post += c.w; else talk += c.w;
    });
    return { all, post, talk };
  }
  function streak() {
    let n = 0, d = new Date();
    for (let i = 0; i < 30; i++) {
      const s = isoDate(d);
      const p = pctOf(s).all;
      if (p > 0) { n++; d = new Date(d.getTime() - DAY); }
      else if (i === 0) { d = new Date(d.getTime() - DAY); }   // 오늘 아직 안 했으면 어제부터 센다
      else break;
    }
    return n;
  }
  function publishedCount() { return Object.keys(S.published).length; }
  function schedList() {
    return Object.keys(S.scheduled).map((id) => ({ id, when: S.scheduled[id] }))
      .sort((a, b) => String(a.when).localeCompare(String(b.when)));
  }

  /* ── 렌더: 실행 센터 ────────────────── */
  function renderCenter() {
    const t = todayStr(), dn = todayDay(), d = clampDay(dn);
    $('#dayLine').textContent = (dn < 1 ? '루틴 시작 전' : dn > 30 ? '30일 완주' : dn + '일차') + ' · ' + fmtDateW(t);
    $('#daySub').textContent = dn < 1 ? '1일차 날짜가 아직 오지 않았습니다' : dn > 30 ? '30일을 채웠습니다. 다음 30일을 설계하세요' : '30일 중 ' + dn + '일차 · ' + fmtDate(dateOfDay(dn));
    $('#streakChip').textContent = '연속 ' + streak() + '일';

    const p = pctOf(t), done = publishedCount(), sched = schedList().length;
    const total = 100;
    $('#kpis').innerHTML = `
      <div class="kpi pct">
        <div class="spread" style="align-items:flex-end">
          <span class="lab">오늘의 최소 루틴 달성률</span>
          <span class="val" data-k="pct">${p.all}<small>%</small></span>
        </div>
        <div class="bars">
          <div class="brow"><span>포스팅</span><span class="bar"><i style="width:${p.post / 40 * 100}%"></i></span><span>${p.post}/40%</span></div>
          <div class="brow"><span>소통</span><span class="bar blue"><i style="width:${p.talk / 60 * 100}%"></i></span><span>${p.talk}/60%</span></div>
        </div>
      </div>
      <div class="kpi">
        <div><div class="lab">30일 연속 출석</div>
        <div class="val">${streak()}<small>/ 30일</small></div></div>
        <div class="sub">팔로워 1,000명은 30일 루틴의 결과</div>
      </div>
      <div class="kpi">
        <div><div class="lab">발행 완료 / 전체 편수</div>
        <div class="val">${done}<small>/ 60편</small></div></div>
        <div class="sub">예약 대기 ${sched}편 · 남은 ${60 - done}편</div>
      </div>
      <div class="kpi formula">
        <div class="lab">핵심 알고리즘 공식</div>
        <div class="f">대화량 = <b>멈추는 훅</b> × <b>30분 빠른 반응</b> × <b>리포스트</b></div>
        <div class="sub" style="margin-top:4px">셋 중 하나만 0이어도 결과는 0입니다</div>
      </div>`;

    $('#routineScore').textContent = p.all + '% 달성' + (p.all === total ? ' · 오늘 루틴 완료 🎉' : '');
    $('#routineBar').style.width = p.all + '%';
    const on = checksOf(t);
    $('#checks').innerHTML = CHECKS.map((c) => `
      <div class="chk ${on.indexOf(c.id) > -1 ? 'on' : ''}" data-check="${c.id}" role="checkbox" aria-checked="${on.indexOf(c.id) > -1}">
        <span class="box">✓</span>
        <span class="txt">
          <span class="top"><span class="slot ${c.group === 'talk' ? 'talk' : ''}">${c.slot}</span><span class="w">${c.w}%</span></span>
          <span class="lab">${esc(c.label)}</span>
          ${c.note ? `<span class="note">${esc(c.note)}</span>` : ''}
        </span>
      </div>`).join('');

    const am = draftOf(d, 'am'), pm = draftOf(d, 'pm');
    $('#todaySlotHint').textContent = (am ? '아침' : '') + (pm ? ' · 저녁' : '');
    $('#todayDrafts').innerHTML = [am, pm].filter(Boolean).map((x) => draftCard('d' + x.d + '-' + x.s, false)).join('') ||
      '<div class="card"><div class="muted">오늘 날짜에 해당하는 초안이 없습니다. 캘린더에서 골라 쓰세요.</div></div>';
  }

  /* ── 초안 카드 ──────────────────────── */
  function draftCard(id, small) {
    const v = view(id), d = draft(id);
    const slot = v.s === 'pm' ? '저녁' : '아침';
    const done = isDone(id), sched = S.scheduled[id] || '';
    let status = '';
    if (done) status = `<div class="status done">✅ 발행 완료 · ${fmtWhen(S.published[id] && S.published[id].at)} <button class="btn sm ghost" data-a="unpublish" style="margin-left:6px;padding:3px 8px">되돌리기</button></div>`;
    else if (sched) status = `<div class="status sched">🕗 예약 ${fmtWhen(new Date(sched).getTime())} · <button class="btn sm ghost" data-a="edit" style="margin-left:6px;padding:3px 8px">변경</button></div>`;
    return `<div class="draft ${small ? 'small' : ''} ${done ? '' : ''}" data-id="${id}">
      <div data-view>
        <div class="meta">
          <span class="slotname ${v.s === 'pm' ? 'pm' : ''}">${slot}</span>
          ${d ? `<span class="chip lav">${esc(d.kind)}</span>` : ''}
          ${(d ? d.tags : []).map((x) => `<span class="chip">${esc(x)}</span>`).join('')}
          ${done ? '' : sched ? '<span class="chip blue">예약</span>' : '<span class="chip gold">미발행</span>'}
        </div>
        <h3>${esc(v.t)}</h3>
        <div class="body">${esc(v.b)}</div>
        <div class="first"><b>첫 댓글 · 결론·꿀팁</b>${esc(v.f)}</div>
        ${status}
        <div class="acts">
          <button class="btn sm primary" data-a="copy">본문+태그 복사</button>
          <button class="btn sm" data-a="copyfirst">첫 댓글 복사</button>
          <button class="btn sm" data-a="edit">수정·예약</button>
          <button class="btn sm soft" data-a="publish">발행 완료 처리</button>
          <button class="btn sm ghost" data-a="threads">스레드 앱 열기</button>
          <button class="btn sm ghost" data-a="share">공유</button>
        </div>
      </div>
    </div>`;
  }

  function fmtWhen(ts) {
    if (!ts) return '';
    const d = new Date(ts);
    return fmtDate(isoDate(d)) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
  }

  /* ── 렌더: 캘린더 ───────────────────── */
  let calFilter = 'all';
  function renderCal() {
    const t = todayStr();
    const tdn = todayDay();
    const list = [];
    for (let d = 1; d <= 30; d++) {
      const ids = ['d' + d + '-am', 'd' + d + '-pm'];
      const doneN = ids.filter(isDone).length, schedN = ids.filter(isSched).length;
      const pass = calFilter === 'all' ? true : calFilter === 'done' ? doneN > 0 : calFilter === 'sched' ? schedN > 0 : doneN < 2;
      if (!pass) continue;
      const date = isoDate(dateOfDay(d));
      const isToday = date === t;
      list.push(`<div class="calrow ${isToday ? 'today' : ''}" data-day="${d}">
        <button class="calhead" data-toggle="${d}">
          <span class="dnum"><b>${d}</b><span>${d}일차</span></span>
          <span class="t">
            <p><b>아침</b>${esc(view('d' + d + '-am').t)}</p>
            <p><b>저녁</b>${esc(view('d' + d + '-pm').t)}</p>
          </span>
          <span class="dots"><i class="dot2 ${isDone('d' + d + '-am') ? 'done' : isSched('d' + d + '-am') ? 'sched' : ''}"></i><i class="dot2 ${isDone('d' + d + '-pm') ? 'done' : isSched('d' + d + '-pm') ? 'sched' : ''}"></i></span>
          <span class="arrow">▶</span>
        </button>
        <div class="calbody">
          <div class="tiny" style="margin:0 0 8px">${fmtDateW(date)}${isToday ? ' · 오늘' : ''}${tdn === d ? '' : ''}</div>
          ${draftCard('d' + d + '-am', true)}
          ${draftCard('d' + d + '-pm', true)}
        </div>
      </div>`);
    }
    $('#calList').innerHTML = list.join('') || '<div class="card"><div class="muted">조건에 맞는 날짜가 없습니다.</div></div>';
    $$('#calFilters .chip').forEach((b) => {
      const f = b.dataset.f;
      b.classList.toggle('on', f === calFilter);
      if (f === 'sched') b.textContent = '예약 ' + schedList().length;
      if (f === 'done') b.textContent = '발행완료 ' + publishedCount();
      if (f === 'todo') b.textContent = '미발행 ' + (60 - publishedCount());
      if (f === 'all') b.textContent = '전체 60';
    });
    // 오늘 행은 열어 둔다
    const tr = $('.calrow.today');
    if (tr && calFilter === 'all') tr.classList.add('open');
  }

  /* ── 렌더: 프로필 ───────────────────── */
  function renderProfile() {
    $('#pHandle').value = S.profile.handle;
    $('#pBio').value = S.profile.bio;
    $('#pTarget').value = S.profile.target;
    $('#pTopics').value = S.profile.topics;
    $('#pTone').value = S.profile.tone;
    $('#pBan').value = S.profile.ban;
    $('#pStart').value = S.settings.start;
    $('#weeks').innerHTML = WEEKS.map((w) => `
      <div class="week"><span class="tg">${esc(w.target)}</span><b>${esc(w.title)}</b><p>${esc(w.goal)}</p></div>`).join('');
    $('#rules').innerHTML = DAILY_RULES.map((r) => `<li>${esc(r)}</li>`).join('');
    $('#wTable').innerHTML = CHECKS.map((c) => `
      <tr><td>${c.group === 'post' ? '포스팅' : '소통'}</td><td>${esc(c.slot)} · ${esc(c.label)}</td><td class="num">${c.w}%</td></tr>`).join('');
  }

  /* ── 렌더: 성과·이력 ─────────────────── */
  function renderLog() {
    const t = todayStr();
    const r = S.reviews[t] || {};
    $('#revDate').textContent = '오늘 복기 · ' + fmtDateW(t);
    $('#rViews').value = r.views || '';
    $('#rLikes').value = r.likes || '';
    $('#rReplies').value = r.replies || '';
    $('#rFollow').value = r.follow || '';
    $('#rGood').value = r.good || '';
    $('#rHook').value = r.hook || '';

    // 최근 7일
    const days = [];
    for (let i = 6; i >= 0; i--) { const d = new Date(Date.now() - i * DAY); days.push(isoDate(d)); }
    $('#spark').innerHTML = days.map((s) => {
      const v = pctOf(s).all;
      return `<div class="col"><i style="height:${Math.max(3, v)}%;opacity:${v ? 1 : .25}"></i><span>${WD[parseDate(s).getDay()]}</span></div>`;
    }).join('');
    const sumFollow = days.reduce((a, s) => a + (Number((S.reviews[s] || {}).follow) || 0), 0);
    const avg = Math.round(days.reduce((a, s) => a + pctOf(s).all, 0) / 7);
    const best = days.map((s) => ({ s, v: pctOf(s).all })).sort((a, b) => b.v - a.v)[0];
    $('#weekSum').innerHTML = `
      <span class="k">7일 평균 달성률</span><span class="v">${avg}%</span>
      <span class="k">팔로워 증가 합계</span><span class="v">+${sumFollow}</span>
      <span class="k">제일 잘한 날</span><span class="v">${best && best.v ? fmtDate(best.s) + ' (' + best.v + '%)' : '–'}</span>`;

    const hs = S.history.slice().sort((a, b) => String(b.at).localeCompare(String(a.at)));
    $('#histCount').textContent = hs.length + '건';
    $('#histList').innerHTML = hs.length ? hs.map((h) => {
      const v = view(h.id);
      const d = new Date(h.at);
      return `<div class="hist">
        <span class="when">${fmtDate(isoDate(d))}<br>${pad(d.getHours())}:${pad(d.getMinutes())}</span>
        <span class="what"><b>${esc(v.t || h.id)}</b><span class="tiny">${h.note ? esc(h.note) : (v.s === 'pm' ? '저녁' : '아침') + ' 발행'}</span></span>
        <button class="btn sm ghost" data-unpub="${h.id}" style="padding:4px 8px;font-size:11px">취소</button>
      </div>`;
    }).join('') : '<div class="muted">아직 발행 기록이 없습니다. 초안 카드에서 "발행 완료 처리"를 누르면 여기에 쌓입니다.</div>';

    const sc = schedList();
    $('#schedCount').textContent = sc.length + '건';
    $('#schedList').innerHTML = sc.length ? sc.map((x) => {
      const v = view(x.id);
      return `<div class="hist">
        <span class="when">${fmtDate(String(x.when).slice(0, 10))}<br>${String(x.when).slice(11, 16)}</span>
        <span class="what"><b>${esc(v.t)}</b><span class="tiny">D+${draft(x.id) ? draft(x.id).d : '?'} · ${v.s === 'pm' ? '저녁' : '아침'}</span></span>
        <button class="btn sm ghost" data-unsched="${x.id}" style="padding:4px 8px;font-size:11px">취소</button>
      </div>`;
    }).join('') : '<div class="muted">예약한 글이 없습니다. 초안 카드의 "수정·예약"에서 시간을 정해 두세요.</div>';
  }

  function renderAll() {
    renderCenter(); renderCal(); renderProfile(); renderLog(); renderGenSaved(); syncBadges();
  }
  function syncBadges() {
    const has = !!(S.settings.key || '').trim();
    $('#keyBadge').classList.toggle('hidden', !has);
    $('#engineBadge').textContent = has ? 'OpenAI 연결됨 · AI 생성 가능' : '내장 한국어 엔진 · 무료';
  }

  /* ── 탭 ─────────────────────────────── */
  function go(v) {
    $$('#tabs button').forEach((b) => b.classList.toggle('on', b.dataset.v === v));
    $$('.view').forEach((s) => s.classList.toggle('on', s.id === 'v-' + v));
    window.scrollTo({ top: 0, behavior: 'instant' in window ? 'auto' : 'auto' });
  }

  /* ── 복사 ───────────────────────────── */
  async function copy(text, msg) {
    const t = String(text || '');
    try {
      if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(t); }
      else throw new Error('no clipboard');
      toast(msg || '복사했습니다 ✓');
    } catch (e) {
      const ta = document.createElement('textarea');
      ta.value = t; ta.style.position = 'fixed'; ta.style.opacity = '0'; ta.style.top = '0';
      document.body.appendChild(ta); ta.focus(); ta.select();
      let ok = false;
      try { ok = document.execCommand('copy'); } catch (err) { ok = false; }
      document.body.removeChild(ta);
      toast(ok ? (msg || '복사했습니다 ✓') : '복사가 막혔습니다. 길게 눌러 직접 복사해 주세요');
    }
  }
  let toastT = null;
  function toast(m) {
    const el = $('#toast'); el.textContent = m; el.classList.add('on');
    clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove('on'), 2200);
  }

  /* ── 시트 ───────────────────────────── */
  let openSheetId = null;
  function openSheet(id) {
    closeSheet();
    openSheetId = id;
    $('#scrim').classList.add('on');
    $('#' + id).classList.add('on');
  }
  function closeSheet() {
    $('#scrim').classList.remove('on');
    $$('.sheet').forEach((s) => s.classList.remove('on'));
    openSheetId = null;
  }

  /* ── 발행/예약 동작 ──────────────────── */
  function publish(id, note) {
    const v = view(id);
    S.published[id] = { at: Date.now() };
    delete S.scheduled[id];
    S.history = S.history.filter((h) => h.id !== id);
    S.history.push({ id, at: new Date().toISOString(), note: note || '' });
    save(); renderAll();
    toast('발행 완료로 기록했습니다 · 이력에 남았습니다');
  }
  function unpublish(id) {
    delete S.published[id];
    S.history = S.history.filter((h) => h.id !== id);
    save(); renderAll(); toast('발행 기록을 되돌렸습니다');
  }

  /* ── 초안 카드 이벤트 ────────────────── */
  document.addEventListener('click', (e) => {
    const tab = e.target.closest('#tabs button');
    if (tab) { go(tab.dataset.v); return; }

    const goto = e.target.closest('[data-goto]');
    if (goto) { go(goto.dataset.goto); return; }

    const chk = e.target.closest('[data-check]');
    if (chk) {
      const id = chk.dataset.check, t = todayStr(), on = checksOf(t);
      const i = on.indexOf(id);
      if (i > -1) on.splice(i, 1); else on.push(id);
      save(); renderCenter(); renderLog();
      const p = pctOf(t).all;
      if (p === 100) toast('오늘 루틴 100% 달성 🎉');
      return;
    }

    const tg = e.target.closest('[data-toggle]');
    if (tg) { tg.closest('.calrow').classList.toggle('open'); return; }

    const fl = e.target.closest('#calFilters .chip');
    if (fl) { calFilter = fl.dataset.f; renderCal(); return; }

    const act = e.target.closest('[data-a]');
    if (act) {
      const card = act.closest('.draft');
      const id = card && card.dataset.id;
      if (!id) return;
      const a = act.dataset.a, v = view(id);
      if (a === 'copy') copy(postText(v), '본문+태그를 복사했습니다 ✓');
      else if (a === 'copyfirst') copy(v.f, '첫 댓글을 복사했습니다 ✓');
      else if (a === 'edit') openEdit(id);
      else if (a === 'publish') publish(id);
      else if (a === 'unpublish') unpublish(id);
      else if (a === 'threads') openThreads(id);
      else if (a === 'share') sharePost(id);
      return;
    }

    const up = e.target.closest('[data-unpub]');
    if (up) { unpublish(up.dataset.unpub); return; }
    const us = e.target.closest('[data-unsched]');
    if (us) { delete S.scheduled[us.dataset.unsched]; save(); renderAll(); toast('예약을 취소했습니다'); return; }

    if (e.target.closest('[data-close]') || e.target.id === 'scrim') { closeSheet(); return; }
  });

  function openThreads(id) {
    const v = view(id);
    const url = 'https://www.threads.net/intent/post?text=' + encodeURIComponent(postText(v));
    window.open(url, '_blank', 'noopener');
  }
  async function sharePost(id) {
    const v = view(id);
    const data = { text: postText(v) };
    try {
      if (navigator.share) { await navigator.share(data); }
      else { await copy(data.text, '공유를 지원하지 않아 본문을 복사했습니다'); }
    } catch (err) { /* 사용자가 취소 */ }
  }

  /* ── 수정·예약 ──────────────────────── */
  let editId = null;
  function openEdit(id) {
    editId = id;
    const v = view(id);
    const d = draft(id);
    $('#editTitle').textContent = '✏️ ' + (d ? 'D+' + d.d + ' ' + (v.s === 'pm' ? '저녁' : '아침') : '글') + ' 수정 · 예약';
    $('#eTitle').value = v.t;
    $('#eBody').value = v.b;
    $('#eFirst').value = v.f;
    $('#eWhen').value = S.scheduled[id] ? String(S.scheduled[id]).slice(0, 16) : '';
    updateLen();
    openSheet('sheetEdit');
  }
  function updateLen() {
    const n = $('#eBody').value.length;
    $('#eLen').textContent = n + '자 · 스레드 권장 500자 이내' + (n > 500 ? ' (초과)' : '');
  }

  /* ── 로컬 생성 엔진 ─────────────────── */
  const HOOKS = {
    wit: ['{t}. 이거 진짜 웃긴데요.', '{t}. 저만 이런 거 아니죠?', '{t} 하다가 알게 된 건데요.', '{t}. 솔직히 저는 한참 몰랐습니다.'],
    calm: ['{t}. 짧게 정리합니다.', '{t}에 대해 아는 만큼만 적어봅니다.', '{t}. 결론부터 말하면 이렇습니다.'],
    ask: ['{t}. 여러분은 어떻게 하세요?', '{t} — 저는 아직 헷갈립니다.', '{t}, 다들 어떻게 생각하세요?'],
    info: ['{t}. 순서만 바꿔도 달라집니다.', '{t}. 3줄로 정리했습니다.', '{t}. 이거 모르면 시간 두 배 씁니다.'],
    empathy: ['{t}. 저도 한참 헤맸습니다.', '{t} 때문에 하루 날린 적 있습니다.', '{t}, 저만 어려웠던 거 아니죠?']
  };
  const TAILS = {
    wit: ['결국 웃으면서 하는 사람이 오래 합니다.', '완벽하게 하려다 시작도 못 했습니다.'],
    calm: ['도구는 도구일 뿐입니다. 쓰는 사람이 기준입니다.', '한 번 써보고 안 맞으면 바꾸면 됩니다.'],
    ask: ['정답이 아니라 경험을 듣고 싶습니다.', '작은 것 하나라도 알려주시면 큰 도움이 됩니다.'],
    info: ['이 순서만 지키면 대부분 해결됩니다.', '외우지 말고 필요할 때 꺼내 쓰세요.'],
    empathy: ['혼자만 그런 거 아니라는 말이 제일 큰 위로였습니다.', '천천히 해도 됩니다. 안 하는 것보다 낫습니다.']
  };
  const ASKS = ['여러분은 어떻게 하고 계세요?', '다른 방법 있으면 알려주세요.', '이거 저만 그런가요?', '여러분은 어느 쪽이 편하세요?'];
  let pickN = 0;
  function pick(arr) { pickN++; return arr[(pickN + Math.floor(Math.random() * arr.length)) % arr.length]; }
  function tagsOf(topic) {
    const w = String(topic || '').replace(/[^\w가-힣\s]/g, ' ').split(/\s+/).filter((x) => x.length > 1).slice(0, 2);
    return '#AI입문' + w.map((x) => ' #' + x).join('');
  }
  function memoLines(memo) {
    return String(memo || '').split(/\n|·|,/).map((s) => s.trim()).filter(Boolean);
  }
  function localNew(o) {
    const topic = (o.topic || '').trim() || 'AI 쓰는 이야기';
    const tone = o.tone || 'calm', len = o.len || 'mid';
    const lines = memoLines(o.memo);
    const hook = pick(HOOKS[tone] || HOOKS.calm).replace('{t}', topic);
    const use = len === 'short' ? lines.slice(0, 1) : len === 'long' ? lines.slice(0, 5) : lines.slice(0, 3);
    const bodyLines = [hook].concat(use.length ? use : [pick(TAILS[tone] || TAILS.calm)]);
    if (len !== 'short') bodyLines.push(pick(TAILS[tone] || TAILS.calm));
    bodyLines.push(pick(ASKS));
    bodyLines.push(tagsOf(topic));
    const tip = lines[0] ? lines[0] : topic;
    return {
      title: topic,
      body: bodyLines.join('\n'),
      first: '한 줄 정리: ' + tip + ' — ' + pick(['처음엔 한 가지만 정해서 반복해 보세요.', '도구보다 순서가 먼저입니다.', '오늘 한 번만 써보면 감이 옵니다.'])
    };
  }
  function localRecycle(srcId, style) {
    const v = view(srcId);
    const lines = String(v.b).split('\n').filter(Boolean);
    const ask = lines.filter((l) => l.indexOf('?') > -1).pop() || pick(ASKS);
    const rest = lines.filter((l) => l.indexOf('?') === -1 && l.indexOf('#') === -1);
    let body;
    if (style === 'short') body = [rest[0] || v.t, ask];
    else if (style === 'ask') body = rest.slice(0, 3).concat([pick(['이 부분, 여러분은 어떻게 보세요?', '제 판단이 맞을까요?']), ask]);
    else if (style === 'case') body = rest.slice(0, 3).concat(['제 경험으로는, 처음 한 달이 제일 어려웠습니다.', ask]);
    else body = [pick(['다시 써봤습니다. ' + v.t, v.t + ' — 한 달 뒤 생각은 다릅니다.', '이 글, 지금 보면 조금 다릅니다.'])].concat(rest.slice(0, 3)).concat([ask]);
    body.push(tagsOf(v.t));
    return { title: v.t, body: body.join('\n'), first: v.f };
  }
  function localReply(text, tone) {
    const kw = (String(text).match(/[가-힣]{2,}/g) || []).slice(0, 1)[0] || '이 이야기';
    const bank = {
      empathy: ['저도 똑같았습니다. ' + kw + ' 부분에서 특히 그랬어요.', '이거 읽고 제 일처럼 느껴졌습니다. 힘내세요.', '그 마음 알아요. 저는 그때 그냥 하루 쉬었습니다.'],
      ask: [kw + ' 부분이 궁금합니다. 그때 어떻게 하셨어요?', '혹시 어떤 도구 쓰셨는지 여쭤봐도 될까요?', '그 뒤에는 어떻게 되셨나요?'],
      info: [kw + '는 저는 이렇게 합니다. 먼저 순서를 정하고, 그다음 도구를 고릅니다.', '참고로 저는 한 번에 다 하지 않고 3단계로 나눠서 합니다.', '이 경우엔 "결론 먼저"로 적으면 시간이 절반으로 줄어요.'],
      wit: ['저는 ' + kw + ' 앞에서 늘 존댓말 씁니다. AI도 예의는 지켜야죠 :)', '이거 완전 제 이야기라 소름 돋았습니다.', '저만 그런 줄 알았는데 여기 있었네요.']
    };
    const main = bank[tone] || bank.empathy;
    const others = Object.keys(bank).filter((k) => k !== tone);
    return [pick(main), pick(bank[others[0]]), pick(bank[others[1]])];
  }

  /* ── OpenAI 호출 ────────────────────── */
  function modelName() {
    return S.settings.model === 'custom' ? (S.settings.modelCustom || '').trim() : S.settings.model;
  }
  const SYS = '너는 한국 스레드(Threads) 글쓰기 도우미다. 반말 섞인 구어체, 3~6줄, 첫 줄은 스크롤을 멈추게 하는 훅, 마지막 줄은 답글을 부르는 질문. 과장·광고 문구 금지, 해시태그 1~2개. 결과는 설명 없이 JSON만: {"title":"...","body":"줄바꿈 포함 본문","first":"첫 댓글(결론·꿀팁 한두 문장)"}';
  async function callAI(userPrompt) {
    const key = (S.settings.key || '').trim();
    if (!key) throw new Error('OpenAI 키가 없습니다. ⚙️ 설정에서 넣어 주세요');
    const model = modelName();
    if (!model) throw new Error('모델 이름을 입력해 주세요');
    const res = await fetch('https://api.openai.com/v1/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
      body: JSON.stringify({
        model,
        messages: [{ role: 'system', content: SYS }, { role: 'user', content: userPrompt }],
        temperature: 0.85
      })
    });
    if (!res.ok) {
      const t = await res.text().catch(() => '');
      throw new Error('AI 호출 실패 (' + res.status + ') ' + t.slice(0, 120));
    }
    const j = await res.json();
    const raw = ((j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content) || '').trim();
    const m = raw.match(/\{[\s\S]*\}/);
    if (!m) throw new Error('AI 응답 형식을 읽지 못했습니다');
    const o = JSON.parse(m[0]);
    return { title: o.title || '', body: o.body || '', first: o.first || '' };
  }

  /* ── 생성 결과 렌더 ──────────────────── */
  let lastOut = null;
  function showResult(o, label) {
    lastOut = o;
    $('#genResult').innerHTML = `
      <div class="sect" style="margin-top:14px">
        <div class="sect-h"><h2>${esc(label || '생성 결과')}</h2><span class="hint">한 번 더 읽고 올리세요</span></div>
        <div class="card">
          <div class="fld"><label>제목 / 첫 줄</label><input class="field" id="outTitle" value="${esc(o.title || '')}"></div>
          <div class="fld"><label>본문 + 태그</label><textarea class="field" id="outBody" rows="7">${esc(o.body || '')}</textarea></div>
          <div class="fld"><label>첫 댓글</label><textarea class="field" id="outFirst" rows="3">${esc(o.first || '')}</textarea></div>
          <div class="btnrow">
            <button class="btn sm primary" id="outCopy">본문+태그 복사</button>
            <button class="btn sm" id="outCopyFirst">첫 댓글 복사</button>
            <button class="btn sm ghost" id="outThreads">스레드 앱 열기</button>
            <button class="btn sm soft" id="outSave">내 초안으로 저장</button>
          </div>
        </div>
      </div>`;
    $('#outCopy').onclick = () => copy(postText({ b: $('#outBody').value, t: $('#outTitle').value }));
    $('#outCopyFirst').onclick = () => copy($('#outFirst').value);
    $('#outThreads').onclick = () => window.open('https://www.threads.net/intent/post?text=' + encodeURIComponent(postText({ b: $('#outBody').value })), '_blank', 'noopener');
    $('#outSave').onclick = () => {
      S.generated.unshift({ at: new Date().toISOString(), title: $('#outTitle').value, body: $('#outBody').value, first: $('#outFirst').value });
      S.generated = S.generated.slice(0, 30);
      save(); renderGenSaved(); toast('내 초안에 저장했습니다');
    };
    const el = $('#genResult');
    if (el.scrollIntoView) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  function renderGenSaved() {
    const box = $('#genSaved');
    if (!box) return;
    box.innerHTML = S.generated.length ? S.generated.map((g, i) => `
      <div class="hist">
        <span class="when">${fmtWhen(new Date(g.at).getTime())}</span>
        <span class="what"><b>${esc(g.title || '(제목 없음)')}</b><span class="tiny">${esc(String(g.body).split('\n')[0]).slice(0, 40)}</span></span>
        <button class="btn sm ghost" data-gcopy="${i}" style="padding:4px 8px;font-size:11px">복사</button>
      </div>`).join('') : '<div class="muted">저장한 글이 없습니다. 생성 결과에서 "내 초안으로 저장"을 누르면 여기에 쌓입니다.</div>';
  }

  /* ── 생성 탭 UI ─────────────────────── */
  let genMode = 'new', reStyle = 'hook', rpTone = 'empathy';
  function setGenMode(m) {
    genMode = m;
    $$('#genSeg button').forEach((b) => b.classList.toggle('on', b.dataset.mode === m));
    $('#paneNew').classList.toggle('hidden', m !== 'new');
    $('#paneRe').classList.toggle('hidden', m !== 're');
    $('#paneReply').classList.toggle('hidden', m !== 'reply');
    $('#genModeHint').textContent = m === 'new' ? '키 없이 즉시' : m === 're' ? '내 글 다시 쓰기' : '댓글 3종';
    if (m === 're') fillReSrc();
  }
  function fillReSrc() {
    const sel = $('#reSrc');
    const items = DRAFTS.filter((x) => isDone('d' + x.d + '-' + x.s) || S.edits['d' + x.d + '-' + x.s]);
    const list = items.length ? items : DRAFTS.slice(0, 12);
    sel.innerHTML = list.map((x) => {
      const id = 'd' + x.d + '-' + x.s;
      const v = view(id);
      return `<option value="${id}">D+${x.d} ${x.s === 'pm' ? '저녁' : '아침'} · ${esc(v.t)}${isDone(id) ? ' (발행)' : ''}</option>`;
    }).join('');
  }

  /* ── 설정 ───────────────────────────── */
  function fillSettings() {
    $('#sKey').value = S.settings.key;
    $('#sModel').value = S.settings.model;
    $('#sModelCustom').value = S.settings.modelCustom;
    $('#sModelWrap').classList.toggle('hidden', S.settings.model !== 'custom');
    $('#sThread').value = S.settings.thread;
    $('#sThreadId').value = S.settings.threadId;
    $('#sStart').value = S.settings.start;
  }

  /* ── 이벤트 연결 ────────────────────── */
  function bind() {
    $('#gearBtn').onclick = () => { fillSettings(); openSheet('sheetSettings'); };
    $('#apiBtn').onclick = () => openSheet('sheetApi');
    $('#apiOpenSheet').onclick = () => { fillSettings(); openSheet('sheetSettings'); };
    $('#bulkBtn').onclick = () => { renderBulk(); openSheet('sheetBulk'); };

    $('#resetChecks').onclick = () => {
      if (!confirm('오늘 체크를 모두 지울까요?')) return;
      S.checks[todayStr()] = []; save(); renderCenter(); renderLog(); toast('오늘 체크를 초기화했습니다');
    };

    $$('#genSeg button').forEach((b) => b.onclick = () => setGenMode(b.dataset.mode));
    $$('#reStyle .chip').forEach((b) => b.onclick = () => {
      reStyle = b.dataset.s;
      $$('#reStyle .chip').forEach((x) => x.classList.toggle('on', x === b));
    });
    $$('#rpTone .chip').forEach((b) => b.onclick = () => {
      rpTone = b.dataset.t;
      $$('#rpTone .chip').forEach((x) => x.classList.toggle('on', x === b));
    });

    $('#gTone').innerHTML = TONES.map((t) => `<option value="${t.id}">${t.name} · ${t.hint}</option>`).join('');
    $('#gTone').value = 'wit';

    $('#gLocal').onclick = () => {
      const o = localNew({ topic: $('#gTopic').value, memo: $('#gMemo').value, tone: $('#gTone').value, len: $('#gLen').value });
      showResult(o, '내장 엔진 결과');
    };
    $('#gAI').onclick = () => runAI('new');
    $('#reLocal').onclick = () => showResult(localRecycle($('#reSrc').value, reStyle), '재활용 결과');
    $('#reAI').onclick = () => runAI('re');
    $('#rpLocal').onclick = () => {
      const list = localReply($('#rpText').value, rpTone);
      const body = String($('#rpText').value || '').slice(0, 60);
      lastReply = list;
      $('#genResult').innerHTML = `<div class="sect" style="margin-top:14px">
        <div class="sect-h"><h2>답글 3개</h2><span class="hint">골라 쓰세요</span></div>
        ${list.map((x, i) => `<div class="card" style="margin-bottom:8px"><div class="out">${esc(x)}</div>
          <div class="btnrow" style="margin-top:9px"><button class="btn sm primary" data-rcopy="${i}">이 답글 복사</button></div></div>`).join('')}
        <div class="tiny">상대 글: ${esc(body)}…</div></div>`;
      $$('[data-rcopy]').forEach((b) => b.onclick = () => copy(lastReply[Number(b.dataset.rcopy)], '답글을 복사했습니다 ✓'));
    };
    $('#rpAI').onclick = () => runAI('reply');

    $('#pSave').onclick = () => {
      S.profile.handle = $('#pHandle').value.trim();
      S.profile.bio = $('#pBio').value.trim();
      S.profile.target = $('#pTarget').value.trim();
      S.profile.topics = $('#pTopics').value.trim();
      S.profile.tone = $('#pTone').value.trim();
      S.profile.ban = $('#pBan').value.trim();
      if ($('#pStart').value) S.settings.start = $('#pStart').value;
      save(); renderAll(); toast('프로필과 1일차를 저장했습니다');
    };
    $('#pCopy').onclick = () => copy(profileText(), '프로필 문구를 복사했습니다 ✓');

    $('#exportBtn').onclick = exportJSON;
    $('#sExport').onclick = exportJSON;
    $('#importBtn').onclick = () => $('#importFile').click();
    $('#importFile').onchange = importJSON;
    $('#copyAllBtn').onclick = () => copy(allDraftsText(), '60편 전체를 복사했습니다 ✓');
    $('#wipeBtn').onclick = wipe;
    $('#sWipe').onclick = wipe;

    $('#rSave').onclick = () => {
      const t = todayStr();
      S.reviews[t] = {
        views: $('#rViews').value.trim(), likes: $('#rLikes').value.trim(), replies: $('#rReplies').value.trim(),
        follow: $('#rFollow').value.trim(), good: $('#rGood').value.trim(), hook: $('#rHook').value.trim()
      };
      save(); renderLog(); toast('오늘 복기를 저장했습니다');
    };
    $('#rAI').onclick = reviewAI;

    // 설정 저장
    $('#sModel').onchange = () => $('#sModelWrap').classList.toggle('hidden', $('#sModel').value !== 'custom');
    $('#sSave').onclick = () => {
      S.settings.key = $('#sKey').value.trim();
      S.settings.model = $('#sModel').value;
      S.settings.modelCustom = $('#sModelCustom').value.trim();
      S.settings.thread = $('#sThread').value.trim();
      S.settings.threadId = $('#sThreadId').value.trim();
      if ($('#sStart').value) S.settings.start = $('#sStart').value;
      save(); syncBadges(); renderAll(); closeSheet(); toast('설정을 저장했습니다');
    };
    $('#sTest').onclick = async () => {
      const k = $('#sKey').value.trim();
      if (!k) { toast('키를 먼저 입력해 주세요'); return; }
      toast('연결 확인 중…');
      try {
        const r = await fetch('https://api.openai.com/v1/models', { headers: { Authorization: 'Bearer ' + k } });
        if (r.ok) toast('연결 성공 ✓ 키가 유효합니다');
        else toast('키 확인 실패 (' + r.status + ')');
      } catch (e) { toast('네트워크 오류로 확인하지 못했습니다'); }
    };

    // 수정 시트
    $('#eBody').oninput = updateLen;
    $('#eSave').onclick = () => {
      if (!editId) return;
      S.edits[editId] = { t: $('#eTitle').value, b: $('#eBody').value, f: $('#eFirst').value };
      const w = $('#eWhen').value;
      if (w) S.scheduled[editId] = w; else delete S.scheduled[editId];
      save(); renderAll(); closeSheet(); toast(w ? '수정하고 예약했습니다' : '수정을 저장했습니다');
    };
    $('#eSchedClear').onclick = () => {
      if (!editId) return;
      delete S.scheduled[editId]; save(); renderAll(); closeSheet(); toast('예약을 취소했습니다');
    };

    $('#bulkCopy').onclick = () => {
      const sc = schedList();
      if (!sc.length) { toast('예약한 글이 없습니다'); return; }
      copy(sc.map((x) => '[' + String(x.when).slice(5, 16).replace('T', ' ') + '] ' + postText(view(x.id))).join('\n\n---\n\n'), '예약 글 ' + sc.length + '편을 복사했습니다 ✓');
    };
    $('#bulkDone').onclick = () => {
      const now = new Date();
      const past = schedList().filter((x) => new Date(x.when) <= now);
      if (!past.length) { toast('지난 예약이 없습니다'); return; }
      if (!confirm('지난 예약 ' + past.length + '편을 발행 완료로 처리할까요?')) return;
      past.forEach((x) => publish(x.id, '예약 발행 완료'));
      renderBulk(); toast(past.length + '편을 발행 완료로 처리했습니다');
    };
  }
  let lastReply = [];

  function profileText() {
    const p = S.profile;
    return [p.handle, p.bio, '주제: ' + p.topics, '타깃: ' + p.target].filter(Boolean).join('\n');
  }
  function allDraftsText() {
    return DRAFTS.map((x) => `■ D+${x.d} ${x.s === 'pm' ? '저녁' : '아침'} · ${x.t}\n${x.b}\n\n[첫 댓글] ${x.f}`).join('\n\n────────\n\n');
  }

  async function runAI(kind) {
    let prompt;
    if (kind === 'new') {
      prompt = `주제: ${$('#gTopic').value || '(자유)'}\n내 메모: ${$('#gMemo').value || '(없음)'}\n톤: ${$('#gTone').selectedOptions[0].textContent}\n길이: ${$('#gLen').value}\n타깃 독자: ${S.profile.target}\n피할 표현: ${S.profile.ban}`;
    } else if (kind === 're') {
      const v = view($('#reSrc').value);
      prompt = `아래 내 글을 "${reStyle}" 방향으로 다시 써 줘. 같은 주제, 다른 훅.\n\n제목: ${v.t}\n본문:\n${v.b}`;
    } else {
      prompt = `아래 글/댓글에 달 답글 3개를 만들어 줘. 톤 우선순위: ${rpTone}. 짧게, 복붙하면 티 안 나게.\n\n${$('#rpText').value}`;
    }
    try {
      toast('AI에게 쓰는 중… (몇 초 걸립니다)');
      if (kind === 'reply') {
        const o = await callAI(prompt + '\n\n결과는 {"title":"답글 3개","body":"답글1\n답글2\n답글3","first":""} JSON으로만.');
        const list = String(o.body || '').split('\n').map((x) => x.replace(/^\d+[).]\s*/, '').trim()).filter(Boolean).slice(0, 3);
        if (!list.length) throw new Error('답글 형식을 읽지 못했습니다');
        lastReply = list;
        $('#genResult').innerHTML = `<div class="sect" style="margin-top:14px"><div class="sect-h"><h2>AI 답글 3개</h2><span class="hint">골라 쓰세요</span></div>
          ${list.map((x, i) => `<div class="card" style="margin-bottom:8px"><div class="out">${esc(x)}</div><div class="btnrow" style="margin-top:9px"><button class="btn sm primary" data-rcopy2="${i}">이 답글 복사</button></div></div>`).join('')}</div>`;
        $$('[data-rcopy2]').forEach((b) => b.onclick = () => copy(lastReply[Number(b.dataset.rcopy2)], '답글을 복사했습니다 ✓'));
        return;
      }
      const o = await callAI(prompt);
      showResult(o, 'AI 결과 · ' + modelName());
    } catch (e) {
      toast(e.message || 'AI 호출에 실패했습니다');
      const el = document.createElement('div');
      el.className = 'note-box';
      el.style.marginTop = '10px';
      el.textContent = (e.message || '') + ' — 내장 엔진으로 대신 만들 수 있습니다.';
      $('#genResult').appendChild(el);
    }
  }

  async function reviewAI() {
    const t = todayStr(), r = S.reviews[t] || {};
    const txt = `오늘 노출 ${r.views || 0}, 좋아요 ${r.likes || 0}, 답글 ${r.replies || 0}, 팔로워 +${r.follow || 0}. 잘된 글: ${r.good || '-'}. 내일 훅 후보: ${r.hook || '-'}. 내 계정: ${S.profile.handle}, 타깃 ${S.profile.target}.`;
    try {
      toast('복기 조언 만드는 중…');
      const o = await callAI(txt + '\n\n위 기록을 보고 내일 할 일 3개만 짧게 조언해 줘. 결과는 {"title":"내일 할 일 3개","body":"1) ...\\n2) ...\\n3) ...","first":"한 줄 응원"} JSON으로만.');
      showResult(o, 'AI 복기 조언');
    } catch (e) { toast(e.message || '실패'); }
  }

  function renderBulk() {
    const sc = schedList();
    $('#bulkList').innerHTML = sc.length ? sc.map((x) => {
      const v = view(x.id);
      return `<div class="hist"><span class="when">${fmtDate(String(x.when).slice(0, 10))}<br>${String(x.when).slice(11, 16)}</span>
        <span class="what"><b>${esc(v.t)}</b><span class="tiny">${esc(String(v.b).split('\n')[0]).slice(0, 34)}</span></span>
        <button class="btn sm" data-bthreads="${x.id}" style="padding:4px 8px;font-size:11px">열기</button></div>`;
    }).join('') : '<div class="muted">예약한 글이 없습니다. 초안 카드의 "수정·예약"에서 시각을 정해 두세요.</div>';
    $$('[data-bthreads]').forEach((b) => b.onclick = () => openThreads(b.dataset.bthreads));
  }

  function exportJSON() {
    const blob = new Blob([JSON.stringify(S, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'threads-studio-' + todayStr() + '.json';
    document.body.appendChild(a); a.click(); a.remove();
    toast('JSON 파일로 내보냈습니다 (다운로드 폴더)');
  }
  function importJSON(e) {
    const f = e.target.files && e.target.files[0];
    if (!f) return;
    const rd = new FileReader();
    rd.onload = () => {
      try {
        const d = JSON.parse(String(rd.result));
        if (!d || typeof d !== 'object') throw new Error('형식');
        S = Object.assign(defaultState(), d);
        save(); fillSettings(); renderAll(); closeSheet();
        toast('불러왔습니다 (' + (S.history || []).length + '건 이력)');
      } catch (err) { toast('불러오지 못했습니다. 백업 파일인지 확인해 주세요'); }
    };
    rd.readAsText(f);
    e.target.value = '';
  }
  function wipe() {
    if (!confirm('체크·발행 이력·설정을 모두 지웁니다. 되돌릴 수 없습니다. 계속할까요?')) return;
    localStorage.removeItem(KEY);
    S = seed(defaultState());
    save(); fillSettings(); renderAll(); closeSheet(); toast('초기화했습니다');
  }

  function esc(s) {
    return String(s === undefined || s === null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  /* ── 시작 ───────────────────────────── */
  let inited = false;
  function init() {
    if (inited) return; inited = true;
    // 생성 탭 하단 "저장한 글"
    const holder = document.createElement('div');
    holder.className = 'sect';
    holder.innerHTML = '<div class="sect-h"><h2>내가 저장한 글</h2><span class="hint">최근 30개</span></div><div class="card" id="genSaved"></div>';
    $('#v-gen').appendChild(holder);

    $('#gTopic').placeholder = '예: AI로 견적서 5분에 쓰는 법';
    if (!localStorage.getItem(KEY)) save();   // 첫 실행: 1일차 날짜를 그날로 고정한다
    bind();
    fillSettings(); setGenMode('new'); renderAll();

    // 저장한 글 복사 (위임)
    document.addEventListener('click', (e) => {
      const b = e.target.closest('[data-gcopy]');
      if (b) { const g = S.generated[Number(b.dataset.gcopy)]; if (g) copy(postText({ b: g.body, t: g.title })); }
    });

    if ('serviceWorker' in navigator && location.protocol.startsWith('http')) {
      navigator.serviceWorker.register('./sw.js').catch(() => {});
    }
  }
  document.addEventListener('DOMContentLoaded', init);
  if (document.readyState !== 'loading') init();
})();
