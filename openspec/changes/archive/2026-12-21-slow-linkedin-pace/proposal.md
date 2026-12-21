## Why

On 2026-12-17, with 5 seconds between requests, LinkedIn answered 429 seven
times in 18 requests, and again on the second request after a 15-minute
cool-down. The owner decided to try a slower pace.

## What Changes

- 12 seconds between LinkedIn requests instead of 5. A full page of 10 new
  postings takes about 2 minutes, so a call reads up to 2 of them; 100 new
  postings take about 22 minutes, in several calls.
- Everything else stays: page limit, retries, cool-downs, reading in parts.

12 is a first value, not a studied one. It has not been tried against
LinkedIn: the owner asked to deploy without sending requests, and tries it in
a real search.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `provider-linkedin`: the minimum wait between requests.

## Impact

- `providers/linkedin.md` (the reader takes the value from it), tests,
  `CHANGELOG.md`.
