# Forward-Looking Weekend Development Roadmap

**Created:** 2026-12-15

> This is a plan for future work, not a record of completed work. Only add an item to a progress log after you actually complete it and commit the resulting change.

## Suggested cadence

- **Saturday:** one focused implementation task with a measurable outcome.
- **Sunday:** tests, edge cases, documentation, and a short technical note.
- **Weekdays:** optional small fixes or learning exercises when time permits.
- Keep the cadence sustainable; do not create empty commits to fill the graph.

## Redis-Learning

- [ ] Build a small cache-aside service with TTL and explicit cache invalidation.
- [ ] Compare cache hit/miss latency using a repeatable benchmark script.
- [ ] Implement a Redis-backed rate limiter and test fixed-window versus sliding-window behavior.
- [ ] Document persistence, eviction policies, and failure behavior with reproducible examples.

## OrderSphere

- [ ] Add integration tests for the order lifecycle and invalid state transitions.
- [ ] Add idempotency handling for repeated order-submission requests.
- [ ] Measure database query performance and document indexes that improve the slowest paths.
- [ ] Add structured logs and tests for SLA-breach detection.

## Handmade-Haven

- [ ] Add tests for checkout, payment status transitions, and order ownership authorization.
- [ ] Review API validation and error handling for product, cart, and order routes.
- [ ] Test image upload limits, MIME validation, and failure cleanup.
- [ ] Document the end-to-end order lifecycle and payment edge cases.

## Criticizer

- [ ] Add tests for OAuth callback failures, session expiry, and protected routes.
- [ ] Add resilient handling for external movie API timeouts and rate limits.
- [ ] Test chat-history persistence and ownership boundaries.
- [ ] Document provider fallback behavior and configuration.

## Cerevix-AI

- [ ] Add tests for resume parsing edge cases and malformed uploads.
- [ ] Evaluate ATS scoring against a small, manually reviewed test set.
- [ ] Add timeout, retry, and provider-error handling for LLM requests.
- [ ] Document PDF generation limits and authentication boundaries.

## Sentinel-Axon

- [ ] Add integration tests for event ingestion, incident creation, and outcome updates.
- [ ] Test API-key validation, workspace isolation, and malformed telemetry payloads.
- [ ] Add a reproducible local development setup with Docker Compose.
- [ ] Document event schema versioning and ingestion failure behavior.

## Portfolio

- [ ] Add automated smoke tests for core routes and the contact flow.
- [ ] Audit accessibility, metadata, and image loading on mobile and desktop viewports.
- [ ] Document the architecture, deployment topology, and operational trade-offs.
- [ ] Add regression tests for the Q&A retrieval and citation-validation path.

## Definition of done for each weekend task

1. A real code, test, configuration, or documentation change exists.
2. The relevant test or validation command has been run.
3. The commit message describes the actual change.
4. The work is pushed to the correct repository branch.
5. The README or project notes are updated when the change affects setup,
   architecture, API behavior, or operational decisions.

Suggested commit format:

```text
feat(redis): add cache-aside example with TTL
fix(orders): reject invalid order state transition
test(auth): cover expired refresh token
docs(sentinel): document telemetry event schema
```
