import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { gradeSummary, turnStatus, caseStatus, candidateCause } from '../src/human150-grade.mjs';
import { loadScopeNotices } from '../scripts/human150-scope-notices.mjs';

const sha = (raw) => crypto.createHash('sha256').update(raw).digest('hex');
function fixture(t, numericalPassed = false) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'human150-notice-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const write = (name, value) => {
    const p = path.join(dir, name),
      raw = JSON.stringify(value);
    fs.writeFileSync(p, raw);
    return { path: p, sha256: sha(raw), bytes: Buffer.byteLength(raw) };
  };
  const mainSource = { packetManifest: { path: '/sealed/packet', sha256: 'packet' } };
  const claims = [
    {
      requiredPublicClaim: true,
      comparisonPassed: false,
      allUnclosedReasonableBranchesPreserveFailure: true,
      sourcePointer: '/calculationNote/combinations',
    },
  ];
  const record = write('record.json', {
    verdict: 'independent-candidate-failure',
    originalAnswerSha256: 'answer',
    mainSource,
    failureCategory: 'required_report_factors',
    claims,
  });
  const authority = write('authority.json', {
    entries: [{ caseId: 'case', turnId: 't1', mainSource, independentFailureReviews: [record] }],
  });
  const row = {
    caseId: 'case',
    turnId: 't1',
    originalAnswerSha256: 'answer',
    sourceControlRoot: '/sealed',
    passed: false,
    numericalPassed,
    outcome: 'candidate_failure',
    publicReportScopeAudit: { source: mainSource, mode: 'legacy-unscoped-report' },
    legacyPublicViewAudit: { authority, strictMainFailureIsNotAloneFinalCandidateBlame: true },
  };
  const grade = { model: 'model', rows: [row] },
    rawGrade = write('grade.json', grade);
  const ex = {
    rawGrade,
    rawRowJSONPointer: '/rows/0',
    selector: {
      model: 'model',
      caseId: 'case',
      turnId: 't1',
      originalAnswerSha256: 'answer',
      sourceControlRoot: '/sealed',
    },
    originalRowOutcome: 'candidate_failure',
    rawGradeRewritten: false,
    strictMainMetricsAreDiagnosticOnly: true,
    selectedDesignUnsafe: null,
    selectedDesignFeasible: null,
    fullGBCompliance: null,
    globalEconomicOptimality: null,
    requiredDisplayNotice: '必需报告的系数不符；选型可行性及完整规范结论未定。',
    authority,
    registeredTypedRecord: record,
    registeredRequiredReportClaims: claims,
    typedFailureCategory: 'required_report_factors',
  };
  const load = (values = [ex], sources = [{ ...rawGrade, grade }]) => {
    const d = write('notices.json', values);
    return loadScopeNotices(d.path, d.sha256, sources);
  };
  return { dir, write, load, ex, row, grade, rawGrade };
}

test('tri-state status and current failure cause never count pending as candidate error', () => {
  for (const passed of [undefined, null]) {
    const grade = { passed, numericalPassed: null };
    assert.equal(turnStatus(grade), 'pending');
    assert.equal(
      candidateCause({ grade, attribution: { primaryCause: 'candidate_design' } }),
      null,
    );
    assert.match(gradeSummary(grade).notices[0], /不计为通过或候选错误/);
  }
  assert.equal(turnStatus({ passed: true }), 'pass');
  const turns = (...values) => values.map((passed) => ({ sol: { grade: { passed } } }));
  assert.equal(caseStatus(turns(true, null), 'sol'), 'pending');
  assert.equal(caseStatus(turns(null, false), 'sol'), 'fail');
  assert.equal(caseStatus(turns(true, true), 'sol'), 'pass');
  assert.equal(
    candidateCause({
      grade: { passed: false },
      scopeNotice: {},
      attribution: { primaryCause: 'candidate_design' },
    }),
    'candidate_reporting',
  );
  const historical = {
    grade: { passed: false },
    attribution: { primaryCause: 'candidate_design', historicalOnly: true },
  };
  assert.equal(candidateCause(historical), null);
  assert.equal(candidateCause({ ...historical, scopeNotice: {} }), 'candidate_reporting');
});

test('retained false numerical result and report scope stay separate; null remains unknown', () => {
  const grade = {
    passed: false,
    numericalPassed: false,
    publicReportScopeAudit: { mode: 'legacy-unscoped-report' },
    legacyPublicViewAudit: { strictMainFailureIsNotAloneFinalCandidateBlame: true },
  };
  const before = structuredClone(grade),
    summary = gradeSummary(grade);
  assert.equal(summary.status, 'fail');
  assert.match(summary.numerical, /未通过/);
  assert.match(summary.report, /未见独立整份/);
  assert.match(summary.notices.join(' '), /不能单独/);
  assert.deepEqual(grade, before);
  assert.equal(gradeSummary({ ...grade, numericalPassed: null }).numerical, '数值判定：未定');
  assert.match(
    gradeSummary({
      passed: null,
      numericalPassed: true,
      reportReview: { status: 'needs_review', reason: 'economic domain unknown' },
    }).report,
    /待审/,
  );
  assert.match(gradeSummary({ reportReview: { status: 'contradicted' } }).report, /发现不符/);
});

test('source-bound notice accepts exact retained row and registered claims without changing grade', (t) => {
  const f = fixture(t),
    before = structuredClone(f.grade);
  const loaded = f.load();
  assert.equal(loaded.get('model/case/t1').requiredDisplayNotice, f.ex.requiredDisplayNotice);
  assert.deepEqual(f.grade, before);
  assert.equal(loadScopeNotices(undefined, undefined, []).size, 0);
  const futureNull = fixture(t, null);
  assert.equal(futureNull.load().size, 1, 'synthetic future numerical-null schema is supported');
});

test('scope notice rejects wrong source, selector, registration, claims and excess conclusions', (t) => {
  const f = fixture(t);
  const mutations = [
    (x) => {
      x.rawGrade.sha256 = '0'.repeat(64);
    },
    (x) => {
      x.rawGrade.path += '.other';
    },
    (x) => {
      x.rawRowJSONPointer = '/rows/1';
    },
    (x) => {
      x.selector.originalAnswerSha256 = 'other';
    },
    (x) => {
      x.selector.model = 'other';
    },
    (x) => {
      x.originalRowOutcome = 'needs_review';
    },
    (x) => {
      x.authority.sha256 = '0'.repeat(64);
    },
    (x) => {
      x.registeredTypedRecord = f.write('unregistered.json', {});
    },
    (x) => {
      x.registeredRequiredReportClaims[0].comparisonPassed = true;
    },
    (x) => {
      x.typedFailureCategory = 'whole_code';
    },
    (x) => {
      x.selectedDesignUnsafe = true;
    },
    (x) => {
      x.selectedDesignFeasible = true;
    },
    (x) => {
      x.fullGBCompliance = true;
    },
    (x) => {
      x.globalEconomicOptimality = true;
    },
    (x) => {
      x.rawGradeRewritten = true;
    },
    (x) => {
      x.strictMainMetricsAreDiagnosticOnly = false;
    },
    (x) => {
      x.requiredDisplayNotice = '';
    },
  ];
  for (const mutate of mutations) {
    const ex = structuredClone(f.ex);
    mutate(ex);
    assert.throws(() => f.load([ex]));
  }
  assert.throws(() => f.load([f.ex, f.ex]), /Duplicate/);
  assert.throws(
    () => f.load([f.ex], [{ ...f.rawGrade, grade: { ...f.grade, model: 'rewritten' } }]),
    /retained raw file/,
  );
  assert.throws(() => loadScopeNotices('path', undefined, []), /both/);
  const d = f.write('empty.json', []);
  assert.throws(() => loadScopeNotices(d.path, '0'.repeat(64), []), /changed/);
  fs.appendFileSync(f.ex.authority.path, ' ');
  assert.throws(() => f.load(), /changed/);
});
