import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import ts from 'typescript';
const edition = process.env.SCLAW_REVIEW_EDITION
  ? new URL('file://' + process.env.SCLAW_REVIEW_EDITION.replace(/\/$/, '') + '/')
  : new URL('../../corpora/research150-v4/', import.meta.url);
const source = fs.readFileSync(new URL('../src/v3-data.ts', import.meta.url), 'utf8');
const api = await import(
  'data:text/javascript;base64,' +
    Buffer.from(
      ts.transpileModule(source, {
        compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ES2022 },
      }).outputText,
    ).toString('base64')
);
test(
  'every v4 L4 reference scene uses the certified design model including design loads',
  { skip: !fs.existsSync(new URL('manifest.json', edition)) },
  () => {
    const manifest = JSON.parse(fs.readFileSync(new URL('manifest.json', edition)));
    let turns = 0,
      models = 0;
    for (const c of manifest.cases.filter((c) => c.level === 'L4'))
      for (const t of c.turns) {
        const r = JSON.parse(fs.readFileSync(new URL(t.private, edition))),
          before = JSON.stringify(r),
          truth = r.truths.find((t) => r.optimalDesigns.includes(t.id));
        const projected = api.projectModels(r, truth);
        assert.equal(projected.length, Object.keys(truth.models).length);
        for (const [role, m] of Object.entries(truth.models)) {
          const entry = projected.find(([label]) => label.startsWith(role + ' · '));
          assert.deepEqual(entry[1], m);
          assert(!entry[0].includes('模板'));
          models++;
        }
        assert.equal(JSON.stringify(r), before);
        assert(r.optimumCost > 0);
        assert(r.optimizationProof);
        turns++;
      }
    assert.equal(turns, 84);
    assert(models >= 84);
    console.log(JSON.stringify({ L4Turns: turns, certifiedModels: models }));
  },
);
