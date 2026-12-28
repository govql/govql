import {
  GraphQLError,
} from 'graphql';
import { trace } from '@opentelemetry/api';

const tracer = trace.getTracer('server');

// =============================================================================
// Depth limit
//
// Counts the deepest nesting level of a query, ignoring introspection fields
// (anything starting with __) entirely — they never touch the database so
// there is no cost concern, and their inherently deep ofType chains would
// otherwise trip the limit. SQL planner cost admission handles expensive
// database work independently.
// =============================================================================
function maxDepthOfSelections(selections, fragments) {
  let max = 0;
  for (const sel of selections) {
    if (sel.kind === 'Field') {
      if (sel.name.value.startsWith('__')) continue;
      const child = sel.selectionSet
        ? 1 + maxDepthOfSelections(sel.selectionSet.selections, fragments)
        : 1;
      if (child > max) max = child;
    } else if (sel.kind === 'InlineFragment') {
      const child = maxDepthOfSelections(
        sel.selectionSet.selections,
        fragments
      );
      if (child > max) max = child;
    } else if (sel.kind === 'FragmentSpread') {
      const frag = fragments[sel.name.value];
      if (frag) {
        const child = maxDepthOfSelections(
          frag.selectionSet.selections,
          fragments
        );
        if (child > max) max = child;
      }
    }
  }
  return max;
}

function depthLimitRule(maxDepth) {
  return function DepthLimitRule(context) {
    return {
      Document: {
        leave(node) {
          const fragments = {};
          const operations = [];
          for (const def of node.definitions) {
            if (def.kind === 'FragmentDefinition')
              fragments[def.name.value] = def;
            else if (def.kind === 'OperationDefinition') operations.push(def);
          }
          tracer.startActiveSpan('server.query.calculate_depth', (span) => {
            for (const op of operations) {
              const depth = maxDepthOfSelections(
                op.selectionSet.selections,
                fragments
              );
              span.setAttribute('query.depth', depth);
              if (depth > maxDepth) {
                span.addEvent('query.depth_limit_exceeded');
                context.reportError(
                  new GraphQLError(
                    `Query depth ${depth} exceeds the limit of ${maxDepth}. ` +
                      'Use fewer levels of nesting.'
                  )
                );
              }
            }
            span.end();
          });
        },
      },
    };
  };
}

// =============================================================================
// Grafserv plugin: inject custom validation rules
//
// grafserv builds its `dynamicOptions.validationRules` array during `setPreset`
// and passes that array to graphql-js `validate()` on every request.  Plugins
// can intercept `setPreset` via `grafserv.middleware` to append extra rules.
// =============================================================================
export const validationRulesPlugin = {
  name: 'CustomValidationRules',
  grafserv: {
    middleware: {
      setPreset(next, event) {
        event.validationRules = [
          ...event.validationRules,
          // Hard depth cap — SQL planner cost admission handles expensive work.
          // Introspection fields (__schema, __type, …) are excluded; see the
          // depthLimitRule implementation above for the reasoning.
          depthLimitRule(10),
        ];
        return next();
      },
    },
  },
};
