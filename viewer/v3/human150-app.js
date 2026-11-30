import { mountReference, mountDrawing } from '../src/v3-reference';
import { turnStatus, caseStatus, gradeSummary, candidateCause } from '../src/human150-grade.mjs';
import './style.css';
const $ = (id) => document.getElementById(id);
const n = (tag, text, cls) => {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (cls) e.className = cls;
  return e;
};
const json = (label, value) => {
  const e = n('details');
  e.append(n('summary', label), n('pre', JSON.stringify(value, null, 2)));
  return e;
};
const get = async (url) => {
  const r = await fetch(new URL(url, new URL('../', location.href)));
  if (!r.ok) throw Error(`${r.status}: ${url}`);
  return r;
};
const assetUrl = (f) => new URL('../' + f.url, location.href).href;
const labels = {
  candidate_physical_model: '物理模型',
  candidate_delivery: '交付/执行',
  candidate_design: '设计选择',
  scoring: '评分器',
  candidate_reporting: '结果报告',
};
const cause = (x) => labels[x] || x || '无当前失败';
const storageKey = 'structureclaw-human150-review-notes-v1';
let notes = {};
try {
  notes = JSON.parse(localStorage.getItem(storageKey) || '{}');
} catch {}
function download(name, value) {
  const a = n('a');
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2)], { type: 'application/json' }),
  );
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
async function start() {
  const bank = await (await get('catalogue.json')).json();
  $('edition-label').textContent = 'StructureClaw / ' + bank.edition;
  $('scoring-label').textContent = '维护者本地审阅 · 评分 ' + bank.scoringVersion;
  let chosen,
    ti = 0,
    token = 0,
    cleanup = [],
    filtered = [];
  const status = (c, m) => caseStatus(c.turns, m);
  const badge = (c, m) =>
    `${m} ${c.turns.filter((t) => t[m].grade.passed).length}/${c.turns.length}`;
  const defs = {
    family: ['族', ['STD', 'MM', 'INT']],
    level: ['等级', ['L1', 'L2', 'L3', 'L4']],
    language: ['语言', ['zh', 'en']],
    originGroup: ['来源', ['reuse', 'new']],
    sol: ['sol', ['pass', 'fail', 'pending']],
    luna: ['luna', ['pass', 'fail', 'pending']],
    primaryCause: [
      '失败主因',
      [
        ...new Set(
          bank.cases.flatMap((c) =>
            c.turns.flatMap((t) =>
              ['sol', 'luna']
                .filter((m) => turnStatus(t[m].grade) === 'fail')
                .map((m) => candidateCause(t[m])),
            ),
          ),
        ),
      ]
        .filter(Boolean)
        .sort(),
    ],
  };
  const display = {
    reuse: '复用',
    new: '新编',
    pass: '整题通过',
    fail: '至少一轮未通过',
    pending: '仍有待审轮次',
    zh: '中文',
    en: 'English',
  };
  for (const [key, [title, values]] of Object.entries(defs)) {
    const s = n('select');
    s.id = key;
    s.setAttribute('aria-label', title);
    s.append(new Option('全部' + title, ''));
    for (const v of values) s.append(new Option(display[v] || cause(v), v));
    s.onchange = renderList;
    document.querySelector('.filters').append(s);
  }
  $('search').oninput = renderList;
  function renderList() {
    const q = $('search').value.toLowerCase().trim();
    filtered = bank.cases.filter(
      (c) =>
        (!q || [c.id, c.title, c.sourceId, c.origin].join(' ').toLowerCase().includes(q)) &&
        Object.keys(defs).every(
          (k) =>
            !$(k).value ||
            (k === 'sol' || k === 'luna'
              ? status(c, k) === $(k).value
              : k === 'primaryCause'
                ? c.turns.some((t) =>
                    ['sol', 'luna'].some(
                      (m) =>
                        turnStatus(t[m].grade) === 'fail' && candidateCause(t[m]) === $(k).value,
                    ),
                  )
                : c[k] === $(k).value),
        ),
    );
    $('count').textContent = `${filtered.length} / ${bank.cases.length} 题`;
    $('cases').replaceChildren();
    for (const c of filtered) {
      const b = n('button', undefined, 'case');
      b.dataset.case = c.id;
      b.setAttribute('aria-current', String(c.id === chosen?.id));
      b.append(
        n('strong', `${c.id} · ${c.level}`),
        n('span', c.title, 'case-title'),
        n('small', `${c.family} · ${c.language} · ${display[c.originGroup]}`),
      );
      for (const m of ['sol', 'luna']) b.append(n('span', badge(c, m), 'badge ' + status(c, m)));
      b.onclick = () => select(c, 0);
      $('cases').append(b);
    }
  }
  function select(c, i) {
    chosen = c;
    ti = i;
    history.replaceState(null, '', `#${c.id}?turn=${c.turns[i].id}`);
    renderList();
    show();
  }
  function link(label, f) {
    const a = n('a', label, 'document-link');
    a.href = assetUrl(f);
    a.target = '_blank';
    a.rel = 'noopener';
    return a;
  }
  function zoom(f) {
    const d = n('dialog', undefined, 'zoom-dialog'),
      bar = n('div', undefined, 'zoom-bar'),
      area = n('div', undefined, 'zoom-area'),
      im = n('img');
    im.src = assetUrl(f);
    im.alt = f.name;
    let scale = 1;
    const redraw = () => {
      im.style.width = scale * 100 + '%';
    };
    for (const [label, action] of [
      [
        '放大',
        () => {
          scale *= 1.5;
          redraw();
        },
      ],
      [
        '缩小',
        () => {
          scale = Math.max(0.25, scale / 1.5);
          redraw();
        },
      ],
      ['关闭', () => d.close()],
    ]) {
      const b = n('button', label);
      b.onclick = action;
      bar.append(b);
    }
    bar.append(link('原图', f));
    area.append(im);
    d.append(bar, area);
    document.body.append(d);
    d.onclose = () => d.remove();
    d.showModal();
  }
  async function show() {
    const generation = ++token;
    for (const f of cleanup) f();
    cleanup = [];
    const c = chosen,
      t = c.turns[ti],
      p = $('detail');
    p.replaceChildren();
    p.dataset.ready = 'loading';
    p.dataset.case = c.id;
    p.dataset.turn = t.id;
    const navigation = n('div', undefined, 'turns');
    for (const [label, delta] of [
      ['← 上一题', -1],
      ['下一题 →', 1],
    ]) {
      const b = n('button', label);
      b.onclick = () => {
        const at = filtered.findIndex((x) => x.id === c.id),
          next = filtered[at + delta];
        if (next) select(next, 0);
      };
      b.disabled = !filtered[filtered.findIndex((x) => x.id === c.id) + delta];
      navigation.append(b);
    }
    const exportButton = n('button', '导出全部审阅备注');
    exportButton.id = 'export-notes';
    exportButton.onclick = () =>
      download('structureclaw-review-notes.json', {
        edition: bank.edition,
        manifestSha256: bank.manifestSha256,
        exportedAt: new Date().toISOString(),
        notes,
      });
    navigation.append(exportButton);
    p.append(
      navigation,
      n('div', `${c.family} / ${c.level} · ${c.language} · ${c.origin} · ${c.engine}`, 'meta'),
      n('h2', c.id + ' · ' + c.title),
    );
    if (c.audit) {
      const audit = n('section', undefined, 'audit-verdict');
      audit.append(n('h3', '本次复核 · ' + c.audit.status));
      if (c.audit.issue) audit.append(n('p', c.audit.issue));
      if (c.audit.notes) audit.append(n('p', c.audit.notes));
      audit.append(json('逐题复核记录', c.audit));
      p.append(audit);
    }
    const turns = n('div', undefined, 'turns');
    c.turns.forEach((x, i) => {
      const b = n(
        'button',
        x.id +
          ` · ${['sol', 'luna'].map((m) => m + ':' + { pass: '✓', fail: '×', pending: '待审' }[turnStatus(x[m].grade)]).join(' ')}`,
      );
      b.dataset.turn = x.id;
      b.setAttribute('aria-pressed', String(i === ti));
      b.onclick = () => select(c, i);
      turns.append(b);
    });
    p.append(turns);
    const note = n('textarea');
    note.id = 'review-note';
    note.rows = 3;
    note.placeholder = '本题审阅备注（保存在当前浏览器）';
    note.value = notes[c.id]?.text || '';
    const saved = n('small', '本地保存', 'muted');
    note.oninput = () => {
      notes[c.id] = { text: note.value, updatedAt: new Date().toISOString() };
      try {
        localStorage.setItem(storageKey, JSON.stringify(notes));
        saved.textContent = '已保存到当前浏览器';
      } catch {
        saved.textContent = '浏览器存储不可用，请导出备注备份';
      }
    };
    p.append(n('h3', '审阅备注'), note, saved);
    p.append(n('h3', '候选实际收到的全部材料'));
    const materialNav = n('div', undefined, 'turns'),
      materialBody = n('div');
    p.append(materialNav, materialBody);
    let assetToken = 0;
    async function materials(m) {
      const a = t[m].materials,
        version = ++assetToken;
      materialBody.replaceChildren();
      for (const b of materialNav.children)
        b.setAttribute('aria-pressed', String(b.dataset.model === m));
      materialBody.append(
        n(
          'p',
          `${m} · ${a.files.length} 份本轮附件。工具说明和提示也按投递原件保留。前轮资料可切换轮次查阅。`,
          'muted',
        ),
      );
      const prompt = n('details'),
        promptText = n('pre', '正在读取提示…');
      prompt.append(
        n('summary', '完整实际提示 · ' + m),
        link('打开原始 prompt.txt', a.prompt),
        promptText,
      );
      materialBody.append(prompt);
      get(a.prompt.url)
        .then((r) => r.text())
        .then((s) => {
          if (version === assetToken) promptText.textContent = s;
        })
        .catch(fail);
      const buttons = n('div', undefined, 'attachments'),
        preview = n('div', undefined, 'preview');
      materialBody.append(buttons, preview);
      let dispose = () => {},
        fileToken = 0;
      cleanup.push(() => dispose());
      async function displayFile(f) {
        dispose();
        dispose = () => {};
        const ft = ++fileToken;
        preview.replaceChildren(link('打开原件 / 下载 ' + f.name, f));
        if (/\.png$/i.test(f.name)) {
          const im = n('img');
          im.src = assetUrl(f);
          im.alt = f.name;
          im.dataset.material = 'true';
          const z = n('button', '放大图纸');
          z.onclick = () => zoom(f);
          im.onclick = () => zoom(f);
          preview.append(z, im);
        } else if (/\.dxf$/i.test(f.name)) {
          const host = n('div');
          preview.append(host);
          dispose = mountDrawing(host, assetUrl(f));
        } else {
          const pre = n('pre', '正在读取…');
          preview.append(pre);
          try {
            const txt = await (await get(f.url)).text();
            if (ft === fileToken) pre.textContent = txt;
          } catch (e) {
            fail(e);
          }
        }
      }
      for (const f of a.files) {
        const b = n('button', f.name);
        b.onclick = () => displayFile(f);
        buttons.append(b);
      }
      const tools = n('details'),
        list = n('div', undefined, 'attachments');
      tools.append(n('summary', '实际提供的工具、规范化输入说明及示例'));
      for (const f of a.tools) list.append(link(f.name, f));
      tools.append(list);
      materialBody.append(tools, json('材料 SHA-256 与来源绑定', a));
      if (a.files.length)
        await displayFile(
          a.files.find((f) => /layout.*\.png$/i.test(f.name)) ||
            a.files.find((f) => /\.png$/i.test(f.name)) ||
            a.files[0],
        );
    }
    for (const m of ['sol', 'luna']) {
      const b = n('button', m + ' 的投递原件');
      b.dataset.model = m;
      b.onclick = () => materials(m);
      materialNav.append(b);
    }
    await materials('sol');
    p.append(
      n('h3', '维护者答案 · 参考模型、结果与最优方案'),
      link('本轮完整参考答案 JSON', t.reference),
    );
    const refHost = n('div', undefined, 'reference-host');
    p.append(refHost);
    const pending = [];
    pending.push(
      (async () => {
        const ref = await (await get(t.reference.url)).json();
        if (generation !== token) return;
        cleanup.push(mountReference(refHost, ref, c.id + '-' + t.id, t.derivedReference));
      })(),
    );
    const columns = n('div', undefined, 'answers');
    p.append(columns);
    for (const m of ['sol', 'luna']) {
      const a = t[m],
        box = n('section', undefined, 'answer');
      box.dataset.model = m;
      box.append(
        n('h3', m + ' · ' + { pass: '通过', fail: '未通过', pending: '待审' }[turnStatus(a.grade)]),
        n('p', a.grade.outcome, 'badge ' + turnStatus(a.grade)),
      );
      const summary = gradeSummary(a.grade);
      if (summary.numerical) box.append(n('p', summary.numerical));
      box.append(n('p', summary.report), n('p', summary.reportReason, 'muted'));
      for (const notice of summary.notices) box.append(n('p', notice, 'notice'));
      if (a.scopeNotice) {
        box.append(
          n('h4', '当前必需报告失败范围'),
          n('p', a.scopeNotice.requiredDisplayNotice, 'notice'),
          link('范围说明及原始行绑定', a.scopeNotice.noticeFile),
          link('已注册的独立报告核验', a.scopeNotice.registeredRecordFile),
          link('原始行引用的注册 authority', a.scopeNotice.authorityFile),
        );
      }
      if (a.answerIsDraft)
        box.append(n('p', '此轮未完成交付，下列 answer.json 为保留草稿。', 'notice'));
      box.append(json('新评分失败项及证据映射', a.grade));
      const attribution = a.attribution;
      box.append(n('h4', '人工归因'));
      if (attribution) {
        box.append(
          n(
            'p',
            (attribution.historicalOnly
              ? '历史归因（不代表当前评分主因）：'
              : a.scopeNotice
              ? '历史归因（不替代当前范围说明）：'
              : turnStatus(a.grade) === 'pending'
                ? '历史归因（本轮待审）：'
                : a.grade.passed
                  ? '旧失败已解除 · '
                  : '主因：') + cause(attribution.primaryCause),
          ),
          n('p', '副因：' + ((attribution.secondaryCauses || []).map(cause).join('、') || '无')),
          n('p', attribution.evidenceNotes || attribution.explanation || attribution.reason || ''),
          json('完整归因记录', attribution),
        );
      } else
        box.append(
          n(
            'p',
            a.scopeNotice
              ? '当前失败范围见上方已注册的必需报告说明。'
              : turnStatus(a.grade) === 'pending'
                ? '结果尚待核验，不计为通过或候选错误。'
                : '通过，无当前失败归因。',
            'muted',
          ),
        );
      for (const warning of a.modelExportWarnings || [])
        box.append(n('p', warning + ' 原始答卷保留，评分未更改。', 'notice'));
      if (a.answerParseError) {
        box.append(
          n('p', '原始答卷 JSON 无法解析：' + a.answerParseError, 'notice'),
          link('下载无法解析的原始答卷', a.answer),
        );
        const raw = n('details'),
          pre = n('pre');
        raw.append(n('summary', '原始答卷文本'), pre);
        box.append(raw);
        pending.push(
          get(a.answer.url)
            .then((r) => r.text())
            .then((s) => {
              pre.textContent = s;
            }),
        );
      }
      if (a.answer && !a.answerParseError) {
        box.append(link('原始答卷 JSON', a.answer));
        const summary = n('div', '正在读取作答…');
        box.append(summary);
        pending.push(
          (async () => {
            const value = await (await get(a.answer.url)).json();
            if (generation !== token) return;
            summary.replaceChildren();
            for (const [field, title] of [
              ['design', '设计与截面'],
              ['choice', '截面选择'],
              ['cost', '造价'],
              ['quantities', '主要结果'],
              ['metrics', '指标'],
              ['derived', '派生结果'],
              ['calculationNote', '计算说明'],
            ])
              if (value[field] !== undefined)
                summary.append(
                  n('h4', title),
                  n(
                    'pre',
                    typeof value[field] === 'string'
                      ? value[field]
                      : JSON.stringify(value[field], null, 2),
                  ),
                );
            summary.append(json('完整作答内容', value));
          })(),
        );
      } else if (!a.answer) box.append(n('p', '无封存 answer.json。'));
      if (a.finalMessage) {
        const final = n('details'),
          pre = n('pre', '正在读取…');
        final.append(n('summary', '模型最后回复原文'), link('回复原件', a.finalMessage), pre);
        box.append(final);
        pending.push(
          get(a.finalMessage.url)
            .then((r) => r.text())
            .then((s) => {
              if (generation === token) pre.textContent = s;
            }),
        );
      }
      if (a.models.length) {
        const selector = n('select');
        selector.setAttribute('aria-label', m + ' 作答模型');
        a.models.forEach((x, i) =>
          selector.append(new Option(`${x.role} · ${x.jobId}`, String(i))),
        );
        const host = n('div');
        let dispose = () => {},
          modelToken = 0;
        cleanup.push(() => dispose());
        async function draw() {
          const mt = ++modelToken;
          const model = await (await get(a.models[Number(selector.value)].url)).json();
          if (generation !== token || mt !== modelToken) return;
          dispose();
          host.replaceChildren();
          if (
            ['nodes', 'elements', 'materials', 'sections', 'load_cases'].every((k) =>
              Array.isArray(model[k]),
            ) &&
            model.coordinate_system &&
            model.nodes.every((x) => x && ['x', 'y', 'z'].every((k) => Number.isFinite(x[k]))) &&
            model.elements.every(
              (e) =>
                e &&
                Array.isArray(e.nodes) &&
                e.nodes.every((id) => model.nodes.some((n) => n.id === id)),
            ) &&
            model.load_cases.every((c) => c && Array.isArray(c.loads))
          ) {
            dispose = mountReference(host, { model }, m + '-' + c.id + '-' + t.id);
          } else host.append(n('p', '该封存输入缺少画布所需字段。'), json('原始作答模型', model));
        }
        selector.onchange = () => draw().catch(fail);
        box.append(n('h4', '作答结构模型（封存求解输入）'), selector, host);
        pending.push(draw());
      } else box.append(n('p', '没有可绑定的作答结构模型。', 'muted'));
      box.append(json('执行情况', a.execution));
      columns.append(box);
    }
    try {
      await Promise.all(pending);
      if (generation === token) p.dataset.ready = 'true';
    } catch (e) {
      fail(e);
    }
    function fail(e) {
      if (generation === token) {
        p.dataset.ready = 'error';
        p.append(n('p', e.message, 'error'));
      }
      console.error(e);
    }
  }
  function readLocation() {
    const [id, params] = location.hash.slice(1).split('?'),
      c = bank.cases.find((c) => c.id === id) || bank.cases[0];
    select(
      c,
      Math.max(
        0,
        c.turns.findIndex((t) => t.id === new URLSearchParams(params).get('turn')),
      ),
    );
  }
  readLocation();
  window.addEventListener('hashchange', readLocation);
}
start().catch((e) => {
  console.error(e);
  $('detail').textContent = e.message;
  $('detail').dataset.ready = 'error';
});
