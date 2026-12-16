# Changelog

All notable changes to `govql-mcp-server` are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- `execute_graphql` description and README limits now describe the API's
  PostgreSQL planner-cost limit (error code `PLANNER_COST_LIMIT_EXCEEDED`) and
  5 s execution timeout, replacing the retired ~10-billion-point complexity
  score.

## [0.4.0] — 2026-07-17

*First PyPI release since 0.1.0; also delivers the previously unpublished
0.1.1–0.3.0 changes.*

### Added

- `get_voting_record` tool — per-congress participation and party-loyalty rates
  for a member, from the precomputed voting summaries.
- `compare_voters` tool — pairwise agreement between two members (shared votes,
  agreed count, agreement rate) per congress+chamber, via `vote_similarity`.
- `find_party_defectors` tool — members ranked by lowest own-party agreement in
  a congress, with optional party/chamber filters.

## [0.3.0] — 2026-07-15

*Source-only milestone, dated by its merge to main; never published to PyPI
(first shipped in 0.4.0).*

### Added

- `get_legislator` tool — one member's identity plus full term history and a
  derived `current` term block, by bioguide id.
- `get_vote_with_positions` tool — one vote by id with precomputed tallies and
  per-party breakdown; individual member positions are optional and filterable
  by party/state/position, capped and byte-guarded.

## [0.2.0] — 2026-07-15

*Source-only milestone, dated by its merge to main; never published to PyPI
(first shipped in 0.4.0).*

### Changed

- Minimum supported Python raised to 3.13 (drops 3.10–3.12).

### Added

- `find_legislator` tool — discover members by `name`, `state`, `party`,
  `chamber`, and `district` (matched against their terms), with `current_only`
  (default) and a `limit`. Returns a compact list with each member's
  `bioguideId` and current party/state/chamber/district.
- `find_vote` tool — search roll-call votes by `topic` (free-text over the vote
  question), `chamber`, `congress`, and `category`, newest first, with a `limit`.
- Curated tools cap result size two ways: a `limit` (default 20, max 500) and a
  response-byte guard that truncates oversized payloads and flags `truncated`.
  Discovery results also report `total_matches` — how many rows match the filter
  overall — so callers know when to refine or raise `limit`.

## [0.1.1] — 2026-07-09

*Tagged in git but never published to PyPI (first shipped in 0.4.0).*

### Changed

- `execute_graphql` now points agents at the precomputed derived analytics
  views (`VoteSimilarity`, `MemberPartyAgreement`, and the per-vote /
  per-member tally views) so analytical questions use them directly instead of
  aggregating raw `VotePosition` rows. Also nudges agents to run `list_types()`
  before hand-rolling any multi-row computation, and calls out the derived
  views in the `list_types` tip. Documentation only — no change to the tool
  surface.

## [0.1.0] — 2026-06-01

Initial release.

### Added

- `execute_graphql` tool — passthrough that runs any GraphQL query against
  the GovQL endpoint and returns the result along with a `last_ingest`
  freshness timestamp.
- `list_types` tool — returns the names and kinds of every type in the
  GovQL schema, with an optional case-insensitive `kind` filter.
- `describe_type` tool — returns one GraphQL type's full description
  (fields, arg signatures, input fields, enum values) by name.
- stdio transport (works with Claude Desktop, Claude Code, Cursor, and any
  other MCP-compatible client that supports stdio servers).
- Configuration via `GOVQL_ENDPOINT`, `GOVQL_TIMEOUT_MS`, and `LOG_LEVEL`
  environment variables (all optional — defaults point at the public API).
- Full test suite (23 tests) using FastMCP's in-memory client, including a
  guardrail test that fails if any module writes to stdout.
