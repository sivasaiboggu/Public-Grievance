# Delivery log

Read MASTER_SPEC.md first. Work from main. The existing free demo uses temporary storage.

## Phase 0 · audit complete

Baseline e820de9. See GAP_ANALYSIS.md for evidence. SQLite 53 passed, one PostGIS skip. Migrated PostgreSQL 17 with PostGIS 54 passed. API client 14 passed. Workspace type checks, production web build, Chromium 15 journeys/checks and Android Expo export passed. Docker, native hardware, WebKit, SMTP and GPU runs NOT RUN. No local GPU or Docker engine. Use the requested notebook path for training.

## Phase 1 · workflow repairs

Migration 0006 keeps existing catalog overrides. One appeal per case, written outcome, version checks, notifications and jurisdiction isolation. Server-provided transitions, editable wards, active categories, profile routing and pnpm lock only. Moved Expo styles and shared staff layouts out of pages. Further component extraction remains. Field validation takes precedence over enabling unqualified model predictions. Multilingual keyword hints work without weights.

SQLite 58 passed and one skipped. PostGIS 59 passed. Ruff checks passed. API client 14 passed. Type checks passed. Chromium 15 passed and production build passed on the first workflow revision. Repeat after shared CSS and the final catalog changes.

## Phase 2 · public screens reviewed

[Home](screens/home1366.webp), [phone](screens/home390.webp), [sign-in](screens/sign-in390.webp) and [track](screens/track390.webp). First phone review showed wasted space above the login form. Replaced the photo carousel with a compact masthead, increased tracking input padding, stabilized notices and fixed text-size button names. Second Chromium review completed. No axe WCAG A/AA violations detected on home, tracking, sign in, sign up and help in that scan. No document overflow detected at the eleven specified widths on these five routes. This is not a manual accessibility certification. Public data projection test passed. English, Hindi and Telugu cover home guidance. Other pages and footer links still use English.

## Phase 3 · six browser roles

Production build and 23 Chromium checks passed. Citizen submission, officer review and citizen follow-up were exercised together. Tested field start, senior CSV export, appellate decision and administrator ward save at 390 and 1366. First admin test exposed an object/array mismatch in the settings summary. Corrected the rendering and repeated all tests. These are representative journeys. Coverage does not extend to every action. New draft saving is opt-in on shared devices. Reattach photos after refresh. Acknowledgements include a QR link to dates and status. Voice dictation depends on browser support and may use the browser provider.

## Phase 4 · responsive web checks

Six additional Chromium tests passed on the six role landing pages at eleven widths and heights of 360 and 844. These detect controls crossing the viewport outside scroll regions. They do not certify every dialog, overlap, physical screen or true 200% browser zoom. Both clients type-check. Mobile now reads the recorded deadline. Added a manifest link and public offline fallback. No report response, evidence or session is cached by the service worker. A form already open can keep its opted-in draft. Cold-start offline entry and native device testing remain open.

## Phase 5 · India research run

[Dataset audit, sources, splits and per-class results](DATASETS.md). Of 3,108 labelled RDD India photos, 2,755 survived similarity filtering. Trained four heads on frozen EfficientNet features using 3,501 training images out of 3,993. ONNX replay reproduced four test confusion matrices across 236 images. Every website probe triggered road damage, including all three non-road examples. Keep predictions disabled. The eight-category Bengaluru text benchmark retained 15,075 complaints across disjoint wards. GPU comparisons including IndicBERT fine-tuning and a trained resolution verifier remain outstanding. No independently labelled resolution pairs were available.

## Phase 6 · review tools

Added explanations for nearby photo matches, officer priority changes with resident updates, period filters and help search. The first closing event anchors appeal eligibility. Browser translation depends on local support and retains the original text. Resolution evidence still needs human review.

## Phase 7 · release checks

Added migration 0007, a 15-minute login guard after five failures, jurisdiction filters, response headers and an admin layout fix. Replaced mock sessions in browser scroll checks with seeded accounts. Local PostGIS passed 64 tests before the final overview and metrics edits. The web production build and Expo exports for Android and iOS completed. Manual accessibility, 4G device performance, native parity, clean Docker Compose startup, persistent hosting, SMTP delivery and independent field evaluation remain unverified.

### Verification on the deployed portal

Both local Playwright engines passed all 29 checks with real seeded sign-ins, including six role layouts. SQLite passed 63 tests with the PostGIS case skipped. GitHub Actions at 06bb3cf passed 64 backend tests on PostGIS, the photo-model job, type checks, 14 API client tests and the production web build. The clean install exposed missing worker packages in the lockfile. After that fix the Android step flagged five SDK dependency mismatches.

Render served e16228d on the free demo. The public home, sign-in, tracking, configuration, counts and categories routes returned 200. Chromium at 390 pixels loaded the live portal, switched to Hindi and back to English and opened sign-in. Full role journeys used the local test database. The public instance contains no seeded staff credentials.

The SDK 57 compatibility check and local Android and iOS exports passed after dependency alignment. Hosted Chromium at f5ed633 then exposed a narrow-screen officer control crossing the edge at 320 pixels. Removed the resizing animation, made the search field shrink and kept the divider and collapse action on desktop. The browser test still checks the same boundaries and now names icon controls on failure.

## Scene and closure research

See [research notes](RESEARCH.md). The new development-only image path checks both asset hashes. Its four test confusion matrices matched via the backend. Unlabelled street views remain outside supervised training. The Sahaaya low-rating model failed its usefulness check. No reviewed photo pairs were available for resolution training. Eight resolution input checks passed. IndicBERTv2 loaded on CPU with the pinned tokenizer and completed a three-script forward and backward smoke test.

SQLite passed 67 tests with one PostGIS test skipped. Chromium initially found three reason inputs crossing the mobile edge after duplicate suggestions loaded. The cards now wrap. The test waits for these fields before measuring. The web build and all 29 local Chromium tests passed on rerun.

WebKit passed all 29 local tests. The CPU IndicBERTv2 benchmark completed on all 15,075 records. Drainage improved and seven categories regressed. Keep the experiment offline. Full Colab training is outstanding.

## January 2027 · municipal data and T4 training

Audited 230,383 works and tender records and retained 859 distinct India pothole locations. Replayed 236 test images and four website examples. A separate local inspection cue covers the previously missed manhole example. The internal test decisions were unchanged. Finished staged IndicBERTv2 training on a Colab T4 and verified ONNX parity on the export sample. See [results and limitations](RESEARCH.md). The paired-photo attention code passed gradient and input integrity checks. No independently verified repair dataset was available for fitting. No public model promotion.

## January 2027 · portal and municipality boundaries

[Candidate checks](https://github.com/sivasaiboggu/Public-Grievance/actions/runs/53101477600) for 3727f3a passed 80 backend tests, 14 API client tests and 29 browser tests. The web build, Expo dependency check, Android export and photo rebuild passed. Later draft controls and new browser cases require their own run. See the [release checklist](RELEASE.md).

The [second run](https://github.com/sivasaiboggu/Public-Grievance/actions/runs/53102108988) passed the Android export, backend tests, client checks and 30 browser cases including the six-language phone-width check. The tracking regression matched two live regions. Its assertion now targets the result immediately after the tracking form. Check the latest Actions run for the corrected test.

## Tracking and evidence review

The main run for ef09740 passed 80 API, 14 client and 31 browser tests. Public tracking now uses the saved directory language and can switch languages while displaying a result. The new [private review process](EVIDENCE_REVIEW.md) checks consent, site separation and reviewer agreement before export. No new field outcomes or trained repair models are claimed.

## Civic portal usability

Added an original civic illustration, motion preferences, a separate workflow guide, a direct service-directory skip target, and a tracking timeline. Added browser coverage for six viewport widths and reduced motion. See [demo instructions](DEMO.md) for the separation between public resident features, local staff flows and research.

## Role workspaces and location selection

The free demo has one temporary citizen account and five staff exercises. The exercises share fictional cases in one browser tab. Provisioned accounts continue to use the API with separate roles and permissions. Reopened appeals return to the grievance officer. Case history is searchable in the authenticated appeals queue.

The web report form fills the service when detection is unambiguous and preserves a manual choice. A single location request replaces continuous tracking. Search, map selection, dragging, coordinate entry and cancellation invalidate earlier requests. The landmark remains editable without an external lookup.

[Hosted verification of the role and location update](https://github.com/sivasaiboggu/Public-Grievance/actions/runs/53121990846) passed 80 backend tests with PostGIS, 14 API client tests and 43 browser tests. The production build, Android export and existing ONNX parity check passed. Render served all five staff exercises at 390 px. The [larger image experiment](DATASETS.md#expanded-photo-experiment-with-indian-road-scenes) remains offline.
