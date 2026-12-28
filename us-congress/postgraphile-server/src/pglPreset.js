import { validationRulesPlugin } from './rules.js';
import { makeV4Preset } from 'postgraphile/presets/v4';
import { makePgService } from 'postgraphile/adaptors/pg';
import { PostGraphileAmberPreset } from 'postgraphile/presets/amber';
import ConnectionFilterPlugin from 'postgraphile-plugin-connection-filter';
import { pool } from './db.js';
import {
  OPERATION_ID_SETTING,
  createOperationBudgetId,
  makeCostedPool,
} from './plannerCost.js';

// =============================================================================
// PostGraphile v5 preset
// =============================================================================
export const preset = {
  extends: [
    PostGraphileAmberPreset,
    makeV4Preset({
      dynamicJson: true,
      simpleCollections: 'both',
      disableDefaultMutations: true,
    }),
    // v5-compatible filter plugin (RC; stable v3.0.0 not yet released).
    // Adds the `filter:` argument to all connections with operators like
    // equalTo, greaterThan, in, etc. and cross-table relation filtering.
    ConnectionFilterPlugin.PostGraphileConnectionFilterPreset,
  ],

  // The pool is wrapped so every generated query is costed with EXPLAIN and
  // held to a per-operation planner-cost budget (see plannerCost.js).
  pgServices: [
    makePgService({ pool: makeCostedPool(pool), schemas: ['public'] }),
  ],

  plugins: [validationRulesPlugin],

  schema: {
    // Enable filtering across FK relationships, e.g.
    // votePositions(filter: { vote: { category: { equalTo: "nomination" } } })
    connectionFilterRelations: true,
  },

  grafserv: {
    // Ruru (the v5 GraphiQL replacement) — off in production.
    graphiql: process.env.ENABLE_GRAPHIQL === 'true',

    // CORS is handled in the HTTP server
    cors: false,
  },

  // Per-request PostgreSQL settings. makePgService reads `pgSettings` from the
  // Grafast context and applies them with a transaction-local set_config() at
  // the start of each pool checkout. Every request carries a planner-cost
  // operation ID, so every request now runs inside a transaction (begin,
  // set_config, commit) — previously only requests with an Authorization
  // header did.
  //
  // TODO: replace with real JWT verification and per-role Postgres grants.
  grafast: {
    context: async (requestContext) => {
      const auth = requestContext.headers?.authorization;
      const user = auth ? { id: 1, role: 'app_user' } : null;
      return {
        pgSettings: {
          [OPERATION_ID_SETTING]: createOperationBudgetId(),
          ...(user
            ? {
                role: user.role,
                'jwt.claims.user_id': String(user.id),
              }
            : {}),
        },
      };
    },
  },
};
