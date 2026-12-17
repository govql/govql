import { test } from 'node:test';
import assert from 'node:assert/strict';
import { isSafeError } from 'postgraphile/grafast';

import {
  COST_LIMIT_ERROR_CODE,
  DEFAULT_MAX_PLANNER_COST,
  createPlannerCostAdmission,
  isCostedStatement,
  parseMaxPlannerCost,
} from './plannerCost.js';

const DATA_SQL = 'select __votes__."id" from "public"."votes" as __votes__';
const SET_CONFIG_SQL =
  'select set_config(el->>0, el->>1, true) from json_array_elements($1::json) el';

// Stub logger: records every entry instead of printing.
function stubLogger() {
  const entries = [];
  const record = (level) => (fields, message) =>
    entries.push({ level, fields, message });
  return { entries, info: record('info'), warn: record('warn') };
}

// Stub pg client. `operationId` is what current_setting() returns; `costs`
// maps a statement's SQL text to the Total Cost its EXPLAIN reports.
function stubClient({ operationId = null, costs = {} } = {}) {
  const calls = [];
  return {
    calls,
    released: false,
    release() {
      this.released = true;
    },
    query(config) {
      const text = typeof config === 'string' ? config : config.text;
      calls.push(text);
      if (text.startsWith('select current_setting')) {
        return Promise.resolve({ rows: [{ id: operationId }] });
      }
      if (text.startsWith('EXPLAIN (FORMAT JSON) ')) {
        const sql = text.slice('EXPLAIN (FORMAT JSON) '.length);
        const plan = { 'Total Cost': costs[sql] ?? 1, 'Plan Rows': 10 };
        return Promise.resolve({ rows: [{ 'QUERY PLAN': [{ Plan: plan }] }] });
      }
      return Promise.resolve({ rows: [{ id: 1 }], rowCount: 1 });
    },
  };
}

// Stub pool: hands out the given clients in order.
function stubPool(clients) {
  let i = 0;
  return {
    connect(callback) {
      const client = clients[i++];
      if (typeof callback === 'function') {
        callback(null, client, () => client.release());
        return undefined;
      }
      return Promise.resolve(client);
    },
    end() {
      return 'ended';
    },
  };
}

function setup({ maxCost = 100, clients }) {
  const logger = stubLogger();
  const admission = createPlannerCostAdmission({ maxCost, logger });
  const pool = admission.wrapPool(stubPool(clients));
  return { admission, logger, pool };
}

test('parseMaxPlannerCost: unset or empty → default', () => {
  assert.equal(parseMaxPlannerCost(undefined), DEFAULT_MAX_PLANNER_COST);
  assert.equal(parseMaxPlannerCost(''), DEFAULT_MAX_PLANNER_COST);
});

test('parseMaxPlannerCost: numeric string → number', () => {
  assert.equal(parseMaxPlannerCost('250000'), 250_000);
});

test('parseMaxPlannerCost: zero, negative, or non-numeric → throws', () => {
  for (const raw of ['0', '-5', 'lots', 'Infinity']) {
    assert.throws(() => parseMaxPlannerCost(raw), /positive number/);
  }
});

test('isCostedStatement: data queries are costed', () => {
  assert.equal(isCostedStatement(DATA_SQL), true);
  assert.equal(isCostedStatement('  SELECT 1'), true);
  assert.equal(isCostedStatement('with x as (select 1) select * from x'), true);
  assert.equal(isCostedStatement('/* comment */ select 1'), true);
  assert.equal(isCostedStatement('-- comment\nselect 1'), true);
});

test('isCostedStatement: pgSettings and transaction control are not', () => {
  assert.equal(isCostedStatement(SET_CONFIG_SQL), false);
  for (const sql of ['begin', 'commit', 'rollback', 'savepoint tx']) {
    assert.equal(isCostedStatement(sql), false);
  }
});

test('non-costed statements pass straight through without EXPLAIN', async () => {
  const client = stubClient();
  const { pool } = setup({ clients: [client] });
  const wrapped = await pool.connect();

  await wrapped.query({ text: 'begin' });
  await wrapped.query({ text: SET_CONFIG_SQL, values: ['[]'] });

  assert.deepEqual(client.calls, ['begin', SET_CONFIG_SQL]);
});

test('statement under the limit is explained, run, and logged', async () => {
  const { admission, logger, pool } = setup({ clients: [] });
  const id = admission.createOperationId();
  const client = stubClient({ operationId: id, costs: { [DATA_SQL]: 40 } });
  const costed = admission.wrapPool(stubPool([client]));
  const wrapped = await costed.connect();

  const result = await wrapped.query({ text: DATA_SQL, values: [] });

  assert.equal(result.rowCount, 1);
  assert.equal(client.calls.at(-1), DATA_SQL);
  const [entry] = logger.entries;
  assert.equal(entry.message, 'sql planner cost');
  assert.equal(entry.fields.admitted, true);
  assert.equal(entry.fields.statementCost, 40);
  assert.equal(entry.fields.operationCost, 40);
  assert.equal(entry.fields.sql, DATA_SQL);
  assert.equal(typeof entry.fields.queryMs, 'number');
  assert.equal(pool.end(), 'ended');
});

test('costs add up across checkouts of one operation; over-limit is rejected', async () => {
  const other = 'select 2';
  const { admission, logger } = setup({ clients: [] });
  const id = admission.createOperationId();
  const costs = { [DATA_SQL]: 60, [other]: 50 };
  const first = stubClient({ operationId: id, costs });
  const second = stubClient({ operationId: id, costs });
  const pool = admission.wrapPool(stubPool([first, second]));

  await (await pool.connect()).query({ text: DATA_SQL });
  const wrapped = await pool.connect();

  await assert.rejects(wrapped.query({ text: other }), (error) => {
    assert.equal(isSafeError(error), true);
    assert.equal(error.extensions.code, COST_LIMIT_ERROR_CODE);
    assert.equal(error.extensions.plannerCost, 110);
    assert.equal(error.extensions.limit, 100);
    return true;
  });
  assert.equal(second.calls.includes(other), false, 'rejected SQL never runs');
  assert.equal(logger.entries.at(-1).level, 'warn');
  assert.equal(logger.entries.at(-1).fields.admitted, false);
});

test('once an operation is rejected, its later statements are rejected too', async () => {
  const big = 'select big';
  const small = 'select small';
  const { admission } = setup({ clients: [] });
  const id = admission.createOperationId();
  const client = stubClient({
    operationId: id,
    costs: { [big]: 500, [small]: 1 },
  });
  const wrapped = await admission.wrapPool(stubPool([client])).connect();

  await assert.rejects(wrapped.query({ text: big }));
  await assert.rejects(wrapped.query({ text: small }));
});

test('separate operations have separate budgets', async () => {
  const { admission } = setup({ clients: [] });
  const costs = { [DATA_SQL]: 80 };
  const a = stubClient({ operationId: admission.createOperationId(), costs });
  const b = stubClient({ operationId: admission.createOperationId(), costs });
  const pool = admission.wrapPool(stubPool([a, b]));

  await (await pool.connect()).query({ text: DATA_SQL });
  await (await pool.connect()).query({ text: DATA_SQL });
});

test('SQL outside a GraphQL operation (e.g. introspection) runs uncosted', async () => {
  const introspection = 'with database as (select 1) select 1';
  const client = stubClient({ costs: { [introspection]: 1_000_000 } });
  const { logger, pool } = setup({ clients: [client] });
  const wrapped = await pool.connect();

  await wrapped.query({ text: introspection });

  assert.equal(client.calls.includes(`EXPLAIN (FORMAT JSON) ${introspection}`), false);
  assert.equal(client.calls.at(-1), introspection);
  assert.equal(logger.entries.length, 0);
});

test('a statement whose budget expired is still held to the limit alone', async () => {
  const cheap = 'select cheap';
  const client = stubClient({
    operationId: 'expired-or-unknown-id',
    costs: { [DATA_SQL]: 101, [cheap]: 99 },
  });
  const { pool } = setup({ clients: [client] });
  const wrapped = await pool.connect();

  await assert.rejects(wrapped.query({ text: DATA_SQL }), isSafeError);
  await wrapped.query({ text: cheap });
  await wrapped.query({ text: cheap }); // untracked: no running total
});

test('the operation ID is read once per checkout', async () => {
  const { admission } = setup({ clients: [] });
  const id = admission.createOperationId();
  const client = stubClient({ operationId: id });
  const wrapped = await admission.wrapPool(stubPool([client])).connect();

  await wrapped.query({ text: DATA_SQL });
  await wrapped.query({ text: DATA_SQL });

  const reads = client.calls.filter((t) => t.startsWith('select current_setting'));
  assert.equal(reads.length, 1);
});

test('callback-style connect hands back a wrapped client', async () => {
  const { admission } = setup({ clients: [] });
  const client = stubClient({
    operationId: admission.createOperationId(),
    costs: { [DATA_SQL]: 500 },
  });
  const pool = admission.wrapPool(stubPool([client]));

  const wrapped = await new Promise((resolve, reject) =>
    pool.connect((error, c) => (error ? reject(error) : resolve(c)))
  );

  await assert.rejects(wrapped.query({ text: DATA_SQL }), isSafeError);
});
