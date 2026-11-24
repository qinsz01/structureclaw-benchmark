import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import quantities from '../../lib/requested-quantities.cjs';

const read = (p) => JSON.parse(fs.readFileSync(p));
const sha = (b) => crypto.createHash('sha256').update(b).digest('hex');
const assert = (v, m) => {
  if (!v) throw Error(m);
};
export function exportHuman150({ edition, grades, reviews, out }) {
  edition = fs.realpathSync(edition);
  grades = fs.realpathSync(grades);
  out = path.resolve(out);
  const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
  assert(!out.startsWith(edition + path.sep) && out !== edition, 'Output cannot replace corpus');
  assert(
    !out.startsWith(repo + path.sep) || out.startsWith(path.join(repo, '.bench-work') + path.sep),
    'Evidence output must be ignored or outside git',
  );
  assert(
    !fs.existsSync(out) || fs.readdirSync(out).length === 0,
    'Use a new empty output directory',
  );
  fs.mkdirSync(path.join(out, 'assets'), { recursive: true });
  const manifestBytes = fs.readFileSync(path.join(edition, 'manifest.json')),
    manifest = JSON.parse(manifestBytes);
  assert(
    manifest.cases.length === 150 && manifest.cases.flatMap((c) => c.turns).length === 268,
    'Expected150 cases/268turns',
  );
  const sources = new Map(),
    assets = new Map(),
    contexts = new Map(),
    copies = [];
  function put(source, expected, kind, name = path.basename(source)) {
    assert(fs.statSync(source).isFile(), 'Missing source: ' + source);
    const raw = fs.readFileSync(source),
      hash = sha(raw);
    if (expected) assert(hash === expected, 'Source bytes changed: ' + source);
    const extension = /^\.[a-z0-9]{1,12}$/i.test(path.extname(name))
      ? path.extname(name).toLowerCase()
      : '.txt';
    const url = 'assets/' + hash + extension;
    if (!assets.has(url)) {
      fs.writeFileSync(path.join(out, url), raw, { flag: 'wx' });
      assets.set(url, { url, sha256: hash, bytes: raw.length });
    }
    assert(sha(fs.readFileSync(path.join(out, url))) === hash, 'Copied bytes differ');
    copies.push({ kind, source, sha256: hash, url, name, bytes: raw.length });
    return { name, url, sha256: hash, bytes: raw.length };
  }
  const review = read(reviews),
    failed = new Map(
      (review.currentFailureRows || review.finalFailureRows || []).map((r) => [
        [r.model, r.caseId, r.turnId].join('/'),
        r,
      ]),
    );
  const resolved = new Map(
    (review.resolvedRows || []).map((r) => [[r.model, r.caseId, r.turnId].join('/'), r]),
  );
  const modelNames = { sol: 'gpt-6.1-sol', luna: 'gpt-6-luna' };
  for (const short of ['sol', 'luna']) {
    const filename = path.join(grades, short + '-grade-final-v38.json'),
      g = read(filename);
    assert(
      g.rows.length === 268 && g.cases === 150 && g.manifestSha256 === sha(manifestBytes),
      'Grade scope mismatch',
    );
    sources.set(short, new Map(g.rows.map((r) => [r.caseId + '/' + r.turnId, r])));
  }
  function context(root, pinDescriptor) {
    if (contexts.has(root)) return contexts.get(root);
    const pinPath =
      pinDescriptor?.path ||
      path.join(path.dirname(root), path.basename(root) + '-operator-pin.json');
    const pinRaw = fs.readFileSync(pinPath);
    if (pinDescriptor) assert(sha(pinRaw) === pinDescriptor.sha256, 'Pin changed');
    const pin = JSON.parse(pinRaw);
    function bound(d) {
      const p = path.join(root, d.path),
        raw = fs.readFileSync(p);
      assert(sha(raw) === d.sha256, 'Sealed file changed: ' + p);
      return JSON.parse(raw);
    }
    const index = bound(pin.index),
      inventory = bound(pin.inventory),
      spec = bound(pin.specification);
    const files = new Map(inventory.files.map((f) => [f.path, f]));
    const toolDir = path.join(path.dirname(root), path.basename(root) + '-sessions/public-tools');
    const tm = fs.readFileSync(path.join(toolDir, 'manifest.json'));
    assert(sha(tm) === spec.publicToolManifestSha256, 'Issued tools manifest changed');
    const tools = [
      put(path.join(toolDir, 'manifest.json'), spec.publicToolManifestSha256, 'tools'),
    ];
    for (const f of JSON.parse(tm).files)
      tools.push(put(path.join(toolDir, f.path), f.sha256, 'tools', f.path));
    const c = { index, files, tools };
    contexts.set(root, c);
    return c;
  }
  function candidate(short, c, t) {
    const row = sources.get(short).get(c.id + '/' + t.id);
    assert(row, 'Missing final retained turn');
    const root = row.sourceControlRoot,
      ctx = context(root, row.sealedSourcePin),
      base = 'runs/' + c.id + '/' + t.id;
    function sealed(relative, kind, name) {
      const d = ctx.files.get(relative);
      assert(d, 'Not in sealed inventory: ' + relative);
      return put(path.join(root, relative), d.sha256, kind, name);
    }
    const delivery = read(path.join(root, base, 'input-delivery.json'));
    sealed(base + '/input-delivery.json', 'delivery-proof');
    const files = delivery.files.map((f) => {
      assert(!path.isAbsolute(f.path) && !f.path.split('/').includes('..'), 'Unsafe issued path');
      const rel = base + '/issued-packet/' + t.id + '/' + f.path,
        d = ctx.files.get(rel);
      assert(d?.sha256 === f.sha256, 'Issued inventory differs');
      return sealed(rel, 'material', f.path);
    });
    const prompt = sealed(base + '/prompt.txt', 'prompt');
    const execution = read(path.join(root, base, 'execution.json'));
    sealed(base + '/execution.json', 'execution-proof');
    const answerRel = base + '/answer.json',
      answer = ctx.files.has(answerRel) ? sealed(answerRel, 'answer') : null;
    let value = null,
      answerParseError = null;
    if (answer)
      try {
        value = read(path.join(root, answerRel));
      } catch (error) {
        answerParseError = error.message;
      }
    const turn = ctx.index.turns.find((x) => x.caseId === c.id && x.turnId === t.id);
    assert(turn?.captureComplete, 'Incomplete captured turn');
    const mapping = new Map((row.evidenceMapping || []).map((x) => [x.reported, x.evidenceId]));
    const groups = value?.jobIdsByModel ||
      value?.runIdsByModel ||
      value?.jobIdsByScenario ||
      value?.runIdsByScenario || {
        model: value?.jobIds || value?.runIds || execution.currentJobIds.slice(-1),
      };
    const models = [],
      seen = new Set();
    for (const [role, ids] of Object.entries(groups))
      for (const reported of ids || []) {
        const id = mapping.get(reported) || reported,
          entry = ctx.index.entries.find((x) => x.evidenceId === id || x.runId === id);
        if (!entry?.files?.model || seen.has(role + '/' + entry.files.model.sha256)) continue;
        seen.add(role + '/' + entry.files.model.sha256);
        models.push({
          role,
          jobId: entry.evidenceId,
          ...put(
            path.join(root, entry.files.model.path),
            entry.files.model.sha256,
            'candidate-model',
          ),
        });
      }
    const attemptDirs = fs.readdirSync(path.join(root, base, 'attempts')).sort();
    let finalMessage = null;
    for (const a of attemptDirs) {
      const rel = base + '/attempts/' + a + '/answer.txt';
      if (ctx.files.has(rel)) finalMessage = sealed(rel, 'final-message');
    }
    const key = [modelNames[short], c.id, t.id].join('/');
    const attribution = failed.get(key) || resolved.get(key) || null;
    assert(
      row.passed === true || attribution,
      'Every current failed turn needs manual attribution',
    );
    return {
      grade: row,
      answer,
      models,
      finalMessage,
      attribution,
      execution: {
        candidateStatus: execution.candidateStatus,
        completedTurn: execution.completedTurn,
        elapsedSeconds: execution.elapsedSeconds,
        toolCalls: execution.toolCallsObserved,
        nativeAttempts: execution.currentJobIds.length,
        actualModelCalls: execution.actualModelCalls,
      },
      materials: {
        prompt,
        files,
        tools: ctx.tools,
        sourceControlRoot: root,
        verbatimMessageSha256: delivery.messageSha256,
      },
      answerParseError,
      answerIsDraft: execution.candidateStatus !== 'completed',
    };
  }
  const cases = manifest.cases.map((c) => {
    const turns = c.turns.map((t) => {
      const f = manifest.files.find((f) => f.path === t.private);
      assert(f, 'Missing private binding');
      const source = path.join(edition, t.private),
        reference = put(source, f.sha256, 'reference'),
        r = read(source);
      const d = r.derived?.length
        ? quantities.evaluateDerivedQuantities(r.requests, r.derived)
        : { pass: true, values: [] };
      assert(d.pass, 'Invalid derived reference');
      return {
        id: t.id,
        reference,
        derivedReference: d.values,
        sol: candidate('sol', c, t),
        luna: candidate('luna', c, t),
      };
    });
    return { ...c, originGroup: c.origin === '新编' ? 'new' : 'reuse', turns };
  });
  const catalogue = {
    edition: manifest.edition || 'research150-v4',
    reviewerOnly: true,
    manifestSha256: sha(manifestBytes),
    scoringVersion: 'v3.8',
    summary: { cases: 150, turns: 268, models: 2 },
    cases,
  };
  fs.writeFileSync(path.join(out, 'catalogue.json'), JSON.stringify(catalogue));
  fs.writeFileSync(
    path.join(out, 'export-audit.json'),
    JSON.stringify({
      at: new Date().toISOString(),
      allCopiesByteIdentical: true,
      manifestSha256: sha(manifestBytes),
      sourceReview: { path: reviews, sha256: sha(fs.readFileSync(reviews)) },
      copies,
      assets: [...assets.values()],
    }),
  );
  fs.writeFileSync(
    path.join(out, 'index.html'),
    '<!doctype html><meta charset="utf-8"><title>150题维护者审阅</title><a href="./v3/index.html">打开审阅网站</a><script>location.replace("./v3/index.html"+location.hash)</script>',
  );
  console.log(
    JSON.stringify({
      cases: 150,
      turns: 268,
      modelTurns: 536,
      uniqueAssets: assets.size,
      materialOccurrences: copies.filter((c) => c.kind === 'material').length,
      output: out,
    }),
  );
  return catalogue;
}
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = {};
  for (let i = 2; i < process.argv.length; i += 2) {
    const k = {
      '--edition': 'edition',
      '--grades': 'grades',
      '--reviews': 'reviews',
      '--out': 'out',
    }[process.argv[i]];
    assert(k && process.argv[i + 1], 'Expected explicit paths');
    args[k] = process.argv[i + 1];
  }
  assert(Object.keys(args).length === 4, 'All four paths required');
  exportHuman150(args);
}
