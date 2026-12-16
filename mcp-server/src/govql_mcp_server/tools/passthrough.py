"""The execute_graphql tool — raw passthrough to the GovQL GraphQL endpoint."""

from __future__ import annotations

from typing import Annotated, Any

import httpx
from pydantic import Field

from .. import graphql_client
from ..logger import logger
from ..server import mcp


@mcp.tool
async def execute_graphql(
    query: Annotated[
        str,
        Field(description="A GraphQL query document. Must not be empty."),
    ],
    variables: Annotated[
        dict[str, Any] | None,
        Field(description="Optional GraphQL variables, as a JSON object."),
    ] = None,
) -> dict[str, Any]:
    """Execute a GraphQL query against the GovQL API and return the result.

    GovQL exposes US Congressional data — roll call votes (Congress 93 onward,
    every member's Yea/Nay/Present/Not Voting) and legislators (with terms,
    party, state, chamber) — via PostGraphile v5 at https://api.govql.us/graphql.
    Tables for bills, cosponsors, committees, and committee memberships exist
    in the schema but are not yet populated.

    Beyond the raw tables, GovQL precomputes the expensive cross-cutting
    analytics as **derived views** — prefer these over pulling `VotePosition`
    rows and aggregating yourself. The flagship two are `VoteSimilarity`
    (pairwise agreement between two members in a congress — how often they cast
    the same Yea/Nay) and `MemberPartyAgreement` (how often a member voted with
    each party), alongside per-vote and per-member tally views. Before
    hand-rolling any multi-row computation, call `list_types()` to see the full
    set (each carries a description) and pick the view that already answers the
    question.

    Common values to know (saves you a wrong-guess round-trip):

    - `Vote.category` is a lowercase string. Frequent values: `"nomination"`,
      `"passage"`, `"cloture"`, `"amendment"`, `"procedural"`,
      `"veto-override"`, `"treaty"`. Use `equalTo` to filter.
    - `Vote.chamber` is `"s"` (Senate) or `"h"` (House).
    - `VotePosition.position` is one of `"Yea"`, `"Nay"`, `"Present"`,
      `"Not Voting"` (case-sensitive).
    - `VotePosition.state` is the two-letter USPS code (e.g. `"VT"`, `"CA"`).
    - `VotePosition.party` is `"D"`, `"R"`, or `"I"`.
    - **Legislator names are NOT a field on `VotePosition`.** Traverse the
      `legislatorByBioguideId` relation to reach `firstName`, `lastName`,
      `officialFull`, etc. There is no `name` or `memberName` field.

    Query conventions:

    - Connection fields (`allX`) support Relay pagination: `first: N,
      after: "<cursor>"`, with `pageInfo { endCursor hasNextPage }`. Many
      relations also have a flat `*List` variant (e.g.
      `votePositionsByVoteIdList`) that skips edges/nodes boilerplate.
    - Cross-table filtering uses the connection-filter plugin syntax:
      `filter: { field: { operator: value } }`, e.g.
      `votes(filter: { category: { equalTo: "nomination" } })`.
      Operators include equalTo, in, greaterThan, lessThan, contains, etc.
      Filters can traverse relations and apply to nested *List variants too
      (e.g. `votePositionsByVoteIdList(filter: { state: { equalTo: "VT" } })`).
    - Sorting uses generated enums: `orderBy: VOTED_AT_DESC` (pattern:
      `{FIELD}_ASC` or `{FIELD}_DESC`).
    - Hard limits enforced server-side: max query depth 10, a query-cost
      limit based on PostgreSQL's estimate of the work (error code
      PLANNER_COST_LIMIT_EXCEEDED; use smaller pages or filters), and a 5 s
      execution timeout.

    Returns a dict with `data` (the GraphQL result), `errors` (if any —
    GraphQL errors are returned here as data, not as a tool failure, so you
    can iterate on the query), `last_ingest` (ISO timestamp of when the
    underlying data was last refreshed — votes refresh hourly, legislators
    daily), and `http_status`.

    Schema discovery: call `list_types()` (optionally with
    `kind="OBJECT"`) to see what's queryable, then `describe_type(name)`
    for any type you want to use. Each call returns a small, focused
    payload so you can build up just the picture of the schema you need.

    Examples:

    - Most recent nomination + how VT senators voted (one round-trip):
      `{ allVotes(filter: {category: {equalTo: "nomination"}},
         orderBy: VOTED_AT_DESC, first: 1) {
         nodes { question result resultText votedAt
           votePositionsByVoteIdList(filter: {state: {equalTo: "VT"}}) {
             position party
             legislatorByBioguideId { firstName lastName }
           } } } }`
    - First legislator: `{ allLegislators(first: 1) { nodes { bioguideId
         firstName lastName } } }`
    """
    if not query or not query.strip():
        return {
            "data": None,
            "errors": [{"message": "query must be a non-empty string"}],
            "last_ingest": None,
            "http_status": None,
        }

    try:
        return await graphql_client.execute_graphql(query, variables)
    except httpx.HTTPError as err:
        logger.warning("execute_graphql transport failure: %s", err)
        return {
            "data": None,
            "errors": [
                {
                    "message": (
                        f"Failed to reach GovQL endpoint: {type(err).__name__}: {err}"
                    )
                }
            ],
            "last_ingest": None,
            "http_status": None,
        }
