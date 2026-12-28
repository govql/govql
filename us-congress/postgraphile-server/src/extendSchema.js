import { extendSchema, gql } from 'graphile-utils';
import { access } from 'postgraphile/grafast';

import Embeddings from './embeddings.js';
import HybridSearch from './hybridSearch.js';

const embeddings = new Embeddings();
const hybridSearch = new HybridSearch();

const BillEmbeddingSearchPlugin = extendSchema((build) => {
  const { bills } = build.pgResources;

  return {
    typeDefs: gql`
      type BillEmbeddingSearchResult {
        bill: Bill!
        content: String!
        relevance: Float!
      }

      extend type Query {
        searchBillEmbeddings(
          searchQuery: String!
          limit: Int
        ): [BillEmbeddingSearchResult!]!
      }
    `,

    resolvers: {
      Query: {
        /**
         * Embeds a search query and returns ranked matching bill chunks.
         * @param {unknown} _parent GraphQL resolver parent value.
         * @param {{searchQuery: string, limit?: number}} args Search arguments.
         * @returns {Promise<object[]>} Ranked semantic-search results.
         * @throws {Error} If embedding generation or the database search fails.
         */
        async searchBillEmbeddings(_parent, args) {
          const { searchQuery, limit = 20 } = args;
          const resultLimit = Math.min(Math.max(limit, 1), 100);

          const embedding = await embeddings.getQueryEmbedding(searchQuery);
          const [semanticCandidates, lexicalCandidates] = await Promise.all([
            hybridSearch.getSemanticCandidates(embedding, resultLimit),
            hybridSearch.getLexicalCandidates(searchQuery),
          ]);
          const fusedCandidates = hybridSearch.reciprocalRankFusion(
            [semanticCandidates, lexicalCandidates],
            { idKey: 'bill_id', topK: resultLimit }
          );
          const mergedCandidates = fusedCandidates.map(
            ({ item, rrfScore }) => ({
              ...item,
              relevance: rrfScore,
            })
          );
          const rerankedResults = await embeddings.getRerankedResults(
            searchQuery,
            mergedCandidates
          );
          return rerankedResults.map((row) => ({
            billId: row.bill_id,
            content: row.content,
            relevance: row.relevance,
          }));
        },
      },
    },

    plans: {
      BillEmbeddingSearchResult: {
        bill($result) {
          return bills.get({ bill_id: access($result, 'billId') });
        },
      },
    },
  };
});

export default BillEmbeddingSearchPlugin;
