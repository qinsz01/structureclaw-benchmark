import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { isDeepStrictEqual } from 'node:util';

const sha = (raw) => crypto.createHash('sha256').update(raw).digest('hex');
const assert = (ok, message) => {
  if (!ok) throw Error(message);
};
const sameDescriptor = (a, b) => a?.path === b?.path && a?.sha256 === b?.sha256;
function bound(descriptor) {
  assert(
    descriptor?.path && /^[a-f0-9]{64}$/.test(descriptor.sha256),
    'Invalid notice source binding',
  );
  const raw = fs.readFileSync(descriptor.path);
  assert(sha(raw) === descriptor.sha256, 'Notice source changed: ' + descriptor.path);
  if (descriptor.bytes !== undefined)
    assert(raw.length === descriptor.bytes, 'Notice source size mismatch');
  return JSON.parse(raw);
}

// Source-bound operator sidecars use the same selector and scope restrictions as
// the report renderer. They are exported separately; retained grade JSON stays intact.
export function loadScopeNotices(filename, expectedSha256, gradeSources) {
  assert(
    Boolean(filename) === Boolean(expectedSha256),
    'Scope notices require both path and SHA-256',
  );
  const result = new Map();
  if (!filename) return result;
  const explanations = bound({ path: filename, sha256: expectedSha256 });
  assert(Array.isArray(explanations), 'Scope notices must be an array');
  for (const ex of explanations) {
    const source = gradeSources.find(
      (s) =>
        path.resolve(s.path) === path.resolve(ex.rawGrade?.path || '') &&
        s.sha256 === ex.rawGrade?.sha256,
    );
    assert(source, 'Notice raw grade does not match an exported grade');
    assert(
      isDeepStrictEqual(bound(ex.rawGrade), source.grade),
      'Notice grade data differs from the retained raw file',
    );
    const match = /^\/rows\/(0|[1-9]\d*)$/.exec(ex.rawRowJSONPointer || '');
    const row = match && source.grade.rows[Number(match[1])];
    assert(
      row &&
        ['caseId', 'turnId', 'originalAnswerSha256', 'sourceControlRoot'].every(
          (k) => ex.selector?.[k] === row[k],
        ) &&
        ex.selector.model === source.grade.model,
      'Notice row selector mismatch',
    );
    assert(
      row.passed === false && ex.originalRowOutcome === row.outcome,
      'Notice must describe this retained failed outcome',
    );
    assert(
      ex.rawGradeRewritten === false && ex.strictMainMetricsAreDiagnosticOnly === true,
      'Notice must preserve raw grade and diagnostic scope',
    );
    for (const k of [
      'selectedDesignUnsafe',
      'selectedDesignFeasible',
      'fullGBCompliance',
      'globalEconomicOptimality',
    ])
      assert(ex[k] === null, 'Notice may not assert unreviewed design or whole-code conclusions');
    assert(
      typeof ex.requiredDisplayNotice === 'string' && ex.requiredDisplayNotice.trim(),
      'Missing engineering notice',
    );

    const authority = row.legacyPublicViewAudit?.authority;
    assert(sameDescriptor(ex.authority, authority), 'Notice authority differs from raw grade');
    const registered = bound(ex.authority);
    const entry = registered.entries?.find(
      (e) =>
        e.caseId === row.caseId &&
        e.turnId === row.turnId &&
        isDeepStrictEqual(e.mainSource, row.publicReportScopeAudit?.source) &&
        e.independentFailureReviews?.some((r) => sameDescriptor(r, ex.registeredTypedRecord)),
    );
    assert(entry, 'Notice typed record is not registered for this actual source');
    const record = bound(ex.registeredTypedRecord);
    assert(
      record.verdict === 'independent-candidate-failure' &&
        record.originalAnswerSha256 === row.originalAnswerSha256 &&
        isDeepStrictEqual(record.mainSource, entry.mainSource) &&
        record.failureCategory === ex.typedFailureCategory &&
        isDeepStrictEqual(record.claims, ex.registeredRequiredReportClaims),
      'Notice registered claim mismatch',
    );
    assert(
      record.claims?.length &&
        record.claims.every(
          (c) =>
            c.requiredPublicClaim === true &&
            c.comparisonPassed === false &&
            c.allUnclosedReasonableBranchesPreserveFailure === true,
        ),
      'Notice lacks branch-invariant required report failure',
    );
    const key = [source.grade.model, row.caseId, row.turnId].join('/');
    assert(!result.has(key), 'Duplicate scope notice');
    result.set(key, ex);
  }
  return result;
}
