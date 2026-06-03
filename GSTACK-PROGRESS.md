# GSTACK-PROGRESS

## Methodology (gstack-aligned)

1. Scope lock: CEO + Eng reviews agree scope and out-of-scope.
2. Scaffold + architecture baseline in repo.
3. Implement by slice (small, shippable increments).
4. `/review` after each slice.
5. `/qa` for end-to-end behavior.
6. `/ship` for PR/version/changelog workflow.

## Stage Tracker

- [x] Stage 0: Scope locked (office-hours + plan-ceo-review + plan-eng-review).
- [x] Stage 1: Baseline scaffold created.
- [x] Stage 2: Admin API lifecycle fully working against real storage endpoints.
- [x] Stage 3: Lesson generator quality checks + regenerate behavior hardening.
- [x] Stage 4: Extension live fetch + cache/stale/retry verified in browser.
- [ ] Stage 5: Required test matrix green (pytest + vitest + one E2E).
- [ ] Stage 6: OCI least-privilege policy + rotation runbook finalized.
- [ ] Stage 7: `/review` + `/qa` + `/ship` completed.

## In Progress Now

- Stage 5: E2E happy path execution is blocked by local Chromium launch permissions in this environment.

## Next Immediate Tasks

1. Resolve Playwright/Chromium launch permission issue or run E2E in an environment where browser launch is allowed.
2. Finalize OCI least-privilege policy and key rotation steps.
3. Run `/review` after first implementation slice commit.
4. Run `/qa` after E2E is green.

## Evidence

- Python tests: `6 passed` via `.venv/bin/pytest -q` on June 3, 2026.
- Guardrails: duplicate-step and URL validation in `src/admin_api/service.py`.
- Extension API wiring: `GET /lesson/current/payload` and `GET /lesson/current/markdown`.
- OCI publishing wiring: publish/rollback can upload `published/` artifacts via OCI CLI profile auth.
- Bucket evidence: PAR manifest and lesson objects confirmed in `hackathon-ai-daily-lesson`.
- Extension evidence: live PAR render + offline cached fallback verified manually.
- Extension unit tests: `1 passed` via `npm test -- --run` on June 3, 2026.
- E2E scaffold added: `extension/e2e/popup.e2e.test.js` + `playwright.config.js`.
- E2E execution blocked locally: Chromium launch permission error (`mach_port_rendezvous` permission denied).
- Rich lesson generation: API and CLI now support `topics[]`, `source_links[]`, and `lesson_depth`.
- Source distillation: provided blog links are fetched and summarized into `distilled_points`.
- Prompt-guided generation: `custom_prompt` now steers link distillation and lesson objectives for crisper, more natural bite-size output.
- Extension UX upgrade: wider popup + deep-dive links + random previous lesson loading.

## Out of Scope (deferred)

1. Ask-ready customer response mode.
2. 7-day progressive path.
3. Two-stage staging->promote release lane.
