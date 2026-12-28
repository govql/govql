import { pool } from './db.js';
import { LEXICAL_CANDIDATES_QUERY, STOP_WORDS } from './hybridSearchQueries.js';

class HybridSearch {
  async getSemanticCandidates(embedding, limit = 20) {
    const { rows } = await pool.query(
      `SELECT bill_id, content, relevance
               FROM search_bill_embeddings(
                 $1::vector,
                 $2::integer
               )`,
      [JSON.stringify(embedding), Math.min(Math.max(limit, 1), 100)]
    );
    return rows;
  }
  /**
   * Get ranked lexical search results for the given query
   * @param {*} searchQuery
   * @returns
   */
  async getLexicalCandidates(searchQuery) {
    /**
     * Ranks by title, policy area/subject, then summary. Longer phrases are
     * preferred to single-word matches; stop words are ignored outside phrases.
     */
    const words =
      searchQuery.match(/[\p{L}\p{N}]+/gu)?.map((word) => word.toLowerCase()) ??
      [];
    if (words.length === 0) return [];

    const phrases = [];
    for (let length = words.length; length >= 2; length -= 1) {
      for (let start = 0; start <= words.length - length; start += 1) {
        phrases.push(words.slice(start, start + length).join(' '));
      }
    }

    const terms = [...new Set(words.filter((word) => !STOP_WORDS.has(word)))];
    if (phrases.length === 0 && terms.length === 0) return [];

    const { rows } = await pool.query(LEXICAL_CANDIDATES_QUERY, [
      phrases,
      terms,
      words.length,
      words,
    ]);
    return rows;
  }
  /**
   * Merges multiple ranked result lists using Reciprocal Rank Fusion (RRF).
   *
   * @param {Array<Array<Object>>} rankedLists - Arrays of ranked search result objects.
   * @param {Object} options - Configuration options.
   * @param {number} [options.k=60] - Smoothing constant (default is 60).
   * @param {string} [options.idKey='id'] - Property name used to uniquely identify items.
   * @param {number} [options.topK] - Optional limit for the number of returned results.
   * @returns {Array<{ item: Object, rrfScore: number }>} Sorted array of fused results.
   */
  reciprocalRankFusion(rankedLists, { k = 60, idKey = 'id', topK } = {}) {
    const scores = new Map();
    const items = new Map();

    for (const list of rankedLists) {
      list.forEach((item, index) => {
        const id = item[idKey];
        const rank = index + 1; // RRF uses 1-based ranking
        const score = 1 / (k + rank);

        scores.set(id, (scores.get(id) || 0) + score);
        if (!items.has(id)) {
          items.set(id, item);
        }
      });
    }

    // Sort by highest RRF score first
    const fused = Array.from(scores.entries())
      .map(([id, rrfScore]) => ({
        item: items.get(id),
        rrfScore,
      }))
      .sort((a, b) => b.rrfScore - a.rrfScore);

    return topK ? fused.slice(0, topK) : fused;
  }
}

export default HybridSearch;
