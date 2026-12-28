import assert from 'node:assert/strict';
import { test } from 'node:test';

process.env.DATABASE_URL ??= 'postgresql://test:test@127.0.0.1/test';

const [{ default: HybridSearch }, { pool }] = await Promise.all([
  import('./hybridSearch.js'),
  import('./db.js'),
]);

test('getLexicalCandidates passes all words for candidate prefiltering', async (t) => {
  const rows = [{ bill_id: 'hr1-119', content: 'Health care', relevance: 0.9 }];
  const query = t.mock.method(pool, 'query', async () => ({ rows }));

  const result = await new HybridSearch().getLexicalCandidates(
    'the health of care'
  );

  assert.deepEqual(result, rows);
  assert.deepEqual(query.mock.calls[0].arguments[1][3], [
    'the',
    'health',
    'of',
    'care',
  ]);
});
