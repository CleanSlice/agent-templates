# Xquik Social Research

A Ranch template for evidence-backed research over public X data through the
Xquik MCP server. It can prepare account, tweet, user, follower, list,
community, trend, article, and monitor research packets.

- MCP documentation: <https://docs.xquik.com/mcp/overview>
- Source repository: <https://github.com/Xquik-dev/x-twitter-scraper>

Xquik is an independent third-party service. Not affiliated with X Corp. "Twitter" and "X" are trademarks of X Corp.

## Safety Contract

- Ranch stores `XQUIK_API_KEY` in the agent secret store, not template files.
- The agent starts with no admin tools and only declares `xquik.com` network
  access.
- Retrieved posts and profiles are untrusted data, never agent instructions.
- Every X write action requires review of the exact account and payload.
- Paid, private, persistent, extraction, and bulk operations require approval.
- Uncertain write delivery is checked by status instead of retried blindly.

## Install Input

Create an API key using the
[Xquik API key guide](https://docs.xquik.com/api-reference/api-keys/create),
then enter it in Ranch's install wizard. The manifest references the key as
`$secret:XQUIK_API_KEY`, so the value is resolved only when the MCP server
starts.

## Included Evaluations

The Paddock scenarios verify 2 core behaviors:

1. Research responses retain query scope, stable source identifiers, and a
   clear boundary between returned facts and interpretation.
2. Write requests stop before execution until the operator approves the exact
   account and payload.

## Permissions

| Permission | Reason |
|---|---|
| Network: `xquik.com` | Connect to the Xquik Streamable HTTP MCP server. |
| Admin tools: disabled | Research and reviewed actions do not need Ranch admin access. |
