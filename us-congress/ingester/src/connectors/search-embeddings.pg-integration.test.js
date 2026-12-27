// Verify pgvector storage and the semantic bill-search SQL against the real
// Flyway schema. Skips under `npm test`; run via `npm run test:integration`.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import pg from 'pg';

const url = process.env.INTEGRATION_DATABASE_URL;
const skip = url ? false : 'INTEGRATION_DATABASE_URL not set — run via npm run test:integration';

test('semantic bill search returns the closest chunk once per bill', { skip }, async () => {
  const pool = new pg.Pool({ connectionString: url, max: 1 });
  const client = await pool.connect();
  const billId = `hr${Date.now()}-119`;
  const weakerVector = [1, ...Array(1535).fill(0)];
  const matchingVector = [0, 1, ...Array(1534).fill(0)];
  try {
    await client.query('BEGIN');
    await client.query(
      `INSERT INTO bills (bill_id, bill_type, bill_number, congress, title)
       VALUES ($1, 'hr', 999999, 119, 'Embeddings integration test bill')`,
      [billId],
    );
    await client.query(
      `INSERT INTO embeddings (bill_id, chunk_number, content, embedding)
       VALUES ($1, 0, 'Less relevant chunk', $2::vector),
              ($1, 1, 'Best matching chunk', $3::vector)`,
      [billId, JSON.stringify(weakerVector), JSON.stringify(matchingVector)],
    );

    const { rows } = await client.query(
      `SELECT * FROM search_bill_embeddings($1::vector, $2::integer)`,
      [JSON.stringify(matchingVector), 20],
    );
    assert.equal(rows.length, 1);
    assert.equal(rows[0].bill_id, billId);
    assert.equal(rows[0].content, 'Best matching chunk');
    assert.equal(rows[0].title, 'Embeddings integration test bill');
    assert.equal(rows[0].relevance, 1);
  } finally {
    await client.query('ROLLBACK');
    client.release();
    await pool.end();
  }
});
