# Phase 03.2 provider check (2026-12-01)

Actual Live research was run on AAPL and MSFT with locally configured credentials. No credential values were read into output or committed.

- SEC companyfacts and annual fact selection succeeded for both: AAPL FY ended 2026-09-26; MSFT FY ended 2026-06-30. Recent SEC filing metadata are now included when available.
- Alpha Vantage quote succeeded for both. Alpha Vantage OVERVIEW returned its generic limit/entitlement message for both, so names/classification came from SEC/cached verified sources. This indicates endpoint entitlement/rate restriction, not missing credentials; exact entitlement cannot be distinguished from the response body.
- Monthly adjusted historical prices succeeded for both through the configured market provider path. The route labels provider and retrieval date; raw prices remain in the ignored private cache.
- Purdue API requests occurred, but validation rejected generated findings: AAPL unsupported excerpt/material form; MSFT unsupported numerical claim. One stricter retry also failed AAPL numeric-source validation. Therefore no AI report is recorded as passed; the page retains a pending AI status and diagnostics.

The service now isolates SEC, overview, quote, history and AI failures; SEC filings/facts can still reach AI when Alpha overview is unavailable. SEC source text currently consists of attributable filing metadata and XBRL fact excerpts, not full narrative filing text. Do not treat generated findings as researched narrative until source excerpt validation passes. No DCF is approved from incomplete facts. Alpha endpoint entitlement, successful validated AI report, student disposition and independent verification remain unresolved.
