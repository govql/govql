import assert from 'node:assert/strict';
import { test } from 'node:test';
import Embeddings from './embeddings.js';

test('getQueryEmbedding returns the validated embedding vector', async (t) => {
  const expectedEmbedding = [0.25, 0.75];
  t.mock.method(globalThis, 'fetch', async () => ({
    ok: true,
    json: async () => ({
      model: 'test-model',
      dimensions: expectedEmbedding.length,
      embedding: expectedEmbedding,
    }),
  }));

  const result = await new Embeddings().getQueryEmbedding('health care');

  assert.deepEqual(result, expectedEmbedding);
});

test('getRerankedResults returns the parsed candidates', async (t) => {
  const expectedResults = [
    { bill_id: 'hr1-119', content: 'Health care', relevance: 0.75 },
  ];
  let timeoutMs;
  t.mock.method(AbortSignal, 'timeout', (milliseconds) => {
    timeoutMs = milliseconds;
    return new AbortController().signal;
  });
  t.mock.method(globalThis, 'fetch', async () => ({
    ok: true,
    json: async () => expectedResults,
  }));

  const result = await new Embeddings().getRerankedResults('health care', [
    expectedResults[0],
  ]);

  assert.deepEqual(result, expectedResults);
  assert.equal(timeoutMs, 60_000);
});
