// =============================================================================
// SQL planner-cost admission
//
// Wraps the node-postgres Pool that PostGraphile uses. Before each generated
// data query runs, the wrapper asks PostgreSQL for the query's estimated cost
// (`EXPLAIN`, which plans the query but does not execute it) and adds that
// cost to a budget shared by every statement of the same GraphQL operation.
// A statement that would push its operation past the limit is rejected before
// it runs, and so is every later statement of that operation.
//
// Planner cost is PostgreSQL's estimate in its own abstract units, not time.
// Every costed statement is logged with its estimate and measured timings so
// the limit can be tuned from production data.
//
// How a statement is tied to its operation: pglPreset.js gives each request a
// random ID in pgSettings. PostGraphile applies pgSettings with a
// transaction-local set_config() at the start of every pool checkout, so the
// wrapper reads the ID back with current_setting() once per checkout. SQL
// with no ID (schema introspection, startup) is not part of any request and
// is not costed.
// =============================================================================
import { SafeError } from 'postgraphile/grafast';
import { logger as defaultLogger } from '../logger.js';

export const DEFAULT_MAX_PLANNER_COST = 1_000_000;
export const OPERATION_ID_SETTING = 'govql.operation_id';
export const COST_LIMIT_ERROR_CODE = 'PLANNER_COST_LIMIT_EXCEEDED';

// Budgets are normally finished within the 5 s statement_timeout (db.js); the
// timer only reclaims entries for operations that never finished.
const BUDGET_TTL_MS = 60_000;

/**
 * Parses MAX_GRAPHQL_PLANNER_COST. Unset or empty means the default.
 */
export function parseMaxPlannerCost(raw) {
  if (raw === undefined || raw === '') return DEFAULT_MAX_PLANNER_COST;
  const value = Number(raw);
  if (!Number.isFinite(value) || value <= 0) {
    throw new Error(
      `MAX_GRAPHQL_PLANNER_COST must be a positive number; got "${raw}"`
    );
  }
  return value;
}

// First SQL keyword, skipping leading whitespace and comments.
function leadingKeyword(text) {
  let rest = text;
  for (;;) {
    rest = rest.trimStart();
    if (rest.startsWith('--')) {
      const newline = rest.indexOf('\n');
      if (newline === -1) return '';
      rest = rest.slice(newline + 1);
    } else if (rest.startsWith('/*')) {
      const end = rest.indexOf('*/');
      if (end === -1) return '';
      rest = rest.slice(end + 2);
    } else {
      break;
    }
  }
  return /^[a-z]+/i.exec(rest)?.[0].toLowerCase() ?? '';
}

/**
 * True for data queries that should be costed. Excludes transaction control
 * (begin/commit/…) and PostGraphile's own pgSettings statement,
 * `select set_config(el->>0, el->>1, true) from json_array_elements($1::json) el`.
 */
export function isCostedStatement(text) {
  const keyword = leadingKeyword(text);
  if (keyword === 'with') return true;
  if (keyword !== 'select') return false;
  return !/^\s*select\s+set_config\s*\(/i.test(text);
}

function elapsedMs(startedAt) {
  return Number(process.hrtime.bigint() - startedAt) / 1_000_000;
}

export function createPlannerCostAdmission({
  maxCost,
  logger = defaultLogger,
  budgetTtlMs = BUDGET_TTL_MS,
}) {
  const budgets = new Map();

  function createOperationId() {
    const id = crypto.randomUUID();
    budgets.set(id, { spent: 0, exceeded: false });
    setTimeout(() => budgets.delete(id), budgetTtlMs).unref();
    return id;
  }

  // Synchronous check-and-add: JavaScript runs it without interruption, so
  // two concurrent statements of one operation cannot both slip under the
  // limit. A statement whose budget has already expired is still held to
  // the limit on its own.
  function reserve(operationId, cost) {
    const budget = operationId == null ? undefined : budgets.get(operationId);
    const attempted = (budget?.spent ?? 0) + cost;

    if (budget?.exceeded || attempted > maxCost) {
      if (budget) budget.exceeded = true;
      return { admitted: false, operationCost: attempted };
    }

    if (budget) budget.spent = attempted;
    return { admitted: true, operationCost: attempted };
  }

  function wrapClient(client) {
    let operationIdPromise = null;

    // One read per checkout: pgSettings are applied once at the start of the
    // checkout's transaction and stay constant until it ends.
    function readOperationId() {
      operationIdPromise ??= client
        .query({
          text: `select current_setting('${OPERATION_ID_SETTING}', true) as id`,
        })
        .then((result) => result.rows[0]?.id || null)
        .catch((error) => {
          operationIdPromise = null;
          throw error;
        });
      return operationIdPromise;
    }

    async function costedQuery(config, args) {
      const operationId = await readOperationId();

      // No operation ID means the SQL isn't serving a GraphQL request — e.g.
      // PostGraphile's schema introspection at startup. Run it uncosted.
      if (!operationId) return client.query(...args);

      const explainStarted = process.hrtime.bigint();
      const explain = await client.query({
        text: `EXPLAIN (FORMAT JSON) ${config.text}`,
        values: config.values ?? [],
      });
      const explainMs = elapsedMs(explainStarted);

      const plan = explain.rows[0]?.['QUERY PLAN']?.[0]?.Plan;
      const statementCost = plan?.['Total Cost'];
      if (!Number.isFinite(statementCost)) {
        throw new Error('PostgreSQL EXPLAIN did not return a total plan cost');
      }

      const { admitted, operationCost } = reserve(operationId, statementCost);
      const entry = {
        operationId,
        statementCost,
        estimatedRows: plan['Plan Rows'],
        operationCost,
        maxCost,
        admitted,
        explainMs,
        sql: config.text,
      };

      if (!admitted) {
        logger.warn(entry, 'sql planner cost rejected');
        throw new SafeError(
          `Query is too expensive to run: its estimated database cost ` +
            `(${Math.round(operationCost)}) exceeds the limit of ${maxCost}. ` +
            'Request smaller pages (first: N), add filters, or select fewer ' +
            'nested connections.',
          {
            code: COST_LIMIT_ERROR_CODE,
            plannerCost: operationCost,
            limit: maxCost,
          }
        );
      }

      const queryStarted = process.hrtime.bigint();
      try {
        const result = await client.query(...args);
        logger.info(
          {
            ...entry,
            queryMs: elapsedMs(queryStarted),
            sqlRows: result.rowCount ?? result.rows?.length ?? null,
          },
          'sql planner cost'
        );
        return result;
      } catch (error) {
        logger.info(
          { ...entry, queryMs: elapsedMs(queryStarted), error: error.message },
          'sql planner cost'
        );
        throw error;
      }
    }

    return new Proxy(client, {
      get(target, property) {
        if (property !== 'query') {
          const value = Reflect.get(target, property, target);
          return typeof value === 'function' ? value.bind(target) : value;
        }

        return (...args) => {
          const [first, second] = args;
          const config =
            typeof first === 'string' ? { text: first, values: second } : first;

          // Callback-style calls and statements we don't cost pass straight
          // through. PostGraphile's adaptor uses the promise form.
          if (
            typeof args.at(-1) === 'function' ||
            typeof config?.text !== 'string' ||
            !isCostedStatement(config.text)
          ) {
            return target.query(...args);
          }

          return costedQuery(config, args);
        };
      },
    });
  }

  function wrapPool(pool) {
    return new Proxy(pool, {
      get(target, property) {
        if (property === 'connect') {
          return (...args) => {
            const [callback] = args;
            if (typeof callback === 'function') {
              return target.connect((error, client, release) => {
                callback(error, client ? wrapClient(client) : client, release);
              });
            }
            return target.connect(...args).then(wrapClient);
          };
        }

        const value = Reflect.get(target, property, target);
        return typeof value === 'function' ? value.bind(target) : value;
      },
    });
  }

  return { createOperationId, wrapPool, maxCost };
}

// The server's single admission instance, configured from the environment.
const admission = createPlannerCostAdmission({
  maxCost: parseMaxPlannerCost(process.env.MAX_GRAPHQL_PLANNER_COST),
});
defaultLogger.info(
  { maxPlannerCost: admission.maxCost },
  'sql planner cost admission enabled'
);

export const createOperationBudgetId = admission.createOperationId;
export const makeCostedPool = admission.wrapPool;
