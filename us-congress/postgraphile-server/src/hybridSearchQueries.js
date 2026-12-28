// Words excluded from single-term matching but still retained in phrase matching.
export const STOP_WORDS = new Set([
  'a',
  'about',
  'above',
  'after',
  'again',
  'against',
  'all',
  'am',
  'an',
  'and',
  'any',
  'are',
  'as',
  'at',
  'be',
  'because',
  'been',
  'before',
  'being',
  'below',
  'between',
  'both',
  'but',
  'by',
  'can',
  'could',
  'did',
  'do',
  'does',
  'doing',
  'down',
  'during',
  'each',
  'few',
  'for',
  'from',
  'further',
  'had',
  'has',
  'have',
  'having',
  'he',
  'her',
  'here',
  'hers',
  'herself',
  'him',
  'himself',
  'his',
  'how',
  'i',
  'if',
  'in',
  'into',
  'is',
  'it',
  'its',
  'itself',
  'just',
  'me',
  'more',
  'most',
  'my',
  'myself',
  'no',
  'nor',
  'not',
  'now',
  'of',
  'off',
  'on',
  'once',
  'only',
  'or',
  'other',
  'our',
  'ours',
  'ourselves',
  'out',
  'over',
  'own',
  'same',
  'she',
  'should',
  'so',
  'some',
  'such',
  'than',
  'that',
  'the',
  'their',
  'theirs',
  'them',
  'themselves',
  'then',
  'there',
  'these',
  'they',
  'this',
  'those',
  'through',
  'to',
  'too',
  'under',
  'until',
  'up',
  'very',
  'was',
  'we',
  'were',
  'what',
  'when',
  'where',
  'which',
  'while',
  'who',
  'whom',
  'why',
  'with',
  'would',
  'you',
  'your',
  'yours',
  'yourself',
  'yourselves',
]);

// Finds likely matches before aggregating and normalizing their full text.
const matchingBillIdsCte = `matching_bill_ids AS MATERIALIZED (
  SELECT b.bill_id
  FROM bills b
  WHERE EXISTS (
    SELECT 1
    FROM UNNEST($4::text[]) AS word(term)
    WHERE POSITION(word.term IN LOWER(CONCAT_WS(
      ' ',
      b.title,
      b.official_title,
      b.short_title,
      b.popular_title,
      b.policy_area
    ))) > 0
  )
  UNION
  SELECT subjects.bill_id
  FROM bill_subjects subjects
  WHERE EXISTS (
    SELECT 1
    FROM UNNEST($4::text[]) AS word(term)
    WHERE POSITION(word.term IN LOWER(subjects.subject)) > 0
  )
  UNION
  SELECT summaries.bill_id
  FROM bill_summaries summaries
  WHERE summaries.summary_text IS NOT NULL
    AND EXISTS (
      SELECT 1
      FROM UNNEST($4::text[]) AS word(term)
      WHERE POSITION(word.term IN LOWER(summaries.summary_text)) > 0
    )
)`;

// Collects title, policy-area, subject, and summary text for likely matches.
const billTextCte = `bill_text AS (
  SELECT
    b.bill_id,
    COALESCE(
      NULLIF(b.title, ''),
      NULLIF(b.official_title, ''),
      NULLIF(b.short_title, ''),
      NULLIF(b.popular_title, ''),
      'Bill ' || b.bill_id
    ) AS title_content,
    CONCAT_WS(' ', b.title, b.official_title, b.short_title, b.popular_title) AS title_text,
    CONCAT_WS(E'\\n', NULLIF(b.policy_area, ''), subjects.subjects) AS taxonomy_content,
    CONCAT_WS(' ', b.policy_area, subjects.subjects) AS taxonomy_text,
    summaries.summary_text,
    LEFT(
      REGEXP_REPLACE(
        REGEXP_REPLACE(COALESCE(summaries.summary_text, ''), '<[^>]*>', ' ', 'g'),
        '&[^;]+;',
        ' ',
        'g'
      ),
      6000
    ) AS summary_content
  FROM bills b
  JOIN matching_bill_ids matches ON matches.bill_id = b.bill_id
  LEFT JOIN LATERAL (
    SELECT STRING_AGG(subject, ' ' ORDER BY subject) AS subjects
    FROM bill_subjects
    WHERE bill_id = b.bill_id
  ) subjects ON TRUE
  LEFT JOIN LATERAL (
    SELECT STRING_AGG(summary_text, E'\\n' ORDER BY action_date DESC NULLS LAST, source_updated_at DESC) AS summary_text
    FROM bill_summaries
    WHERE bill_id = b.bill_id
      AND summary_text IS NOT NULL
  ) summaries ON TRUE
)`;

// Normalizes the collected fields so phrase and word matches are case-insensitive.
const normalizedBillTextCte = `normalized AS (
  SELECT
    bill_id,
    title_content,
    taxonomy_content,
    summary_content,
    LOWER(REGEXP_REPLACE(COALESCE(title_text, ''), '[^[:alnum:]]+', ' ', 'g')) AS title_search,
    LOWER(REGEXP_REPLACE(COALESCE(taxonomy_text, ''), '[^[:alnum:]]+', ' ', 'g')) AS taxonomy_search,
    LOWER(
      REGEXP_REPLACE(
        REGEXP_REPLACE(
          REGEXP_REPLACE(COALESCE(summary_text, ''), '<[^>]*>', ' ', 'g'),
          '&[^;]+;',
          ' ',
          'g'
        ),
        '[^[:alnum:]]+',
        ' ',
        'g'
      )
    ) AS summary_search
  FROM bill_text
)`;

// Counts the longest matching phrase and matching standalone terms per field.
const candidateScoresCte = `scored AS (
  SELECT
    n.*,
    COALESCE((
      SELECT MAX(ARRAY_LENGTH(REGEXP_SPLIT_TO_ARRAY(phrase, ' '), 1))
      FROM UNNEST($1::text[]) AS p(phrase)
      WHERE POSITION(' ' || phrase || ' ' IN ' ' || n.title_search || ' ') > 0
    ), 0) AS title_phrase_words,
    COALESCE((
      SELECT COUNT(*)
      FROM UNNEST($2::text[]) AS t(term)
      WHERE POSITION(' ' || term || ' ' IN ' ' || n.title_search || ' ') > 0
    ), 0) AS title_term_hits,
    COALESCE((
      SELECT MAX(ARRAY_LENGTH(REGEXP_SPLIT_TO_ARRAY(phrase, ' '), 1))
      FROM UNNEST($1::text[]) AS p(phrase)
      WHERE POSITION(' ' || phrase || ' ' IN ' ' || n.taxonomy_search || ' ') > 0
    ), 0) AS taxonomy_phrase_words,
    COALESCE((
      SELECT COUNT(*)
      FROM UNNEST($2::text[]) AS t(term)
      WHERE POSITION(' ' || term || ' ' IN ' ' || n.taxonomy_search || ' ') > 0
    ), 0) AS taxonomy_term_hits,
    COALESCE((
      SELECT MAX(ARRAY_LENGTH(REGEXP_SPLIT_TO_ARRAY(phrase, ' '), 1))
      FROM UNNEST($1::text[]) AS p(phrase)
      WHERE POSITION(' ' || phrase || ' ' IN ' ' || n.summary_search || ' ') > 0
    ), 0) AS summary_phrase_words,
    COALESCE((
      SELECT COUNT(*)
      FROM UNNEST($2::text[]) AS t(term)
      WHERE POSITION(' ' || term || ' ' IN ' ' || n.summary_search || ' ') > 0
    ), 0) AS summary_term_hits
  FROM normalized n
)`;

// Applies field priority and phrase-length weighting to each candidate.
const candidateRankingCte = `ranked AS (
  SELECT
    *,
    CASE
      WHEN title_phrase_words > 0
        THEN 0.90 + 0.09 * title_phrase_words::double precision / $3::double precision
      WHEN title_term_hits > 0
        THEN 0.80 + 0.09 * title_term_hits::double precision / GREATEST(CARDINALITY($2::text[]), 1)
      WHEN taxonomy_phrase_words > 0
        THEN 0.70 + 0.09 * taxonomy_phrase_words::double precision / $3::double precision
      WHEN taxonomy_term_hits > 0
        THEN 0.60 + 0.09 * taxonomy_term_hits::double precision / GREATEST(CARDINALITY($2::text[]), 1)
      WHEN summary_phrase_words > 0
        THEN 0.50 + 0.09 * summary_phrase_words::double precision / $3::double precision
      WHEN summary_term_hits > 0
        THEN 0.40 + 0.09 * summary_term_hits::double precision / GREATEST(CARDINALITY($2::text[]), 1)
      ELSE 0
    END AS relevance
  FROM scored
)`;

// Returns the best matching text and relevance, capped to the top 100 bills.
const candidateSelectionQuery = `SELECT
  bill_id,
  CASE
    WHEN title_phrase_words > 0 OR title_term_hits > 0 THEN title_content
    WHEN taxonomy_phrase_words > 0 OR taxonomy_term_hits > 0 THEN taxonomy_content
    ELSE summary_content
  END AS content,
  relevance
FROM ranked
WHERE relevance > 0
ORDER BY relevance DESC, bill_id
LIMIT 100`;

// Assembles the CTEs in dependency order into the query used by lexical search.
export const LEXICAL_CANDIDATES_QUERY = `
WITH
  ${matchingBillIdsCte},
  ${billTextCte},
  ${normalizedBillTextCte},
  ${candidateScoresCte},
  ${candidateRankingCte}
${candidateSelectionQuery}`;
