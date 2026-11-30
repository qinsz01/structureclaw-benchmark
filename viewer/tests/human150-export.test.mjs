import test from 'node:test';
import assert from 'node:assert/strict';
import { reportedJobEntries } from '../scripts/export-human150.mjs';

test('malformed job group is disclosed without guessing IDs or dropping valid groups', () => {
  const input = { current: { jobId: 'wrong-shape' }, upper: ['exact-id', null] };
  const before = structuredClone(input);
  const result = reportedJobEntries(input);
  assert.deepEqual(result.entries, [['upper', 'exact-id']]);
  assert.equal(result.warnings.length, 2);
  assert.match(result.warnings[0], /current.*不是任务 ID 数组/);
  assert.deepEqual(input, before);
  for (const invalid of ['id', null, ['id']]) {
    const got = reportedJobEntries(invalid);
    assert.deepEqual(got.entries, []);
    assert.equal(got.warnings.length, 1);
  }
  assert.deepEqual(reportedJobEntries({ current: ['a', 'b'], upper: [] }), {
    entries: [['current', 'a'], ['current', 'b']], warnings: [],
  });
});
