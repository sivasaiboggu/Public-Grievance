# Baseline audit · 31 December 2026

Checked main at e820de9. This table describes that revision. See PROGRESS.md for subsequent changes. Present means a code path exists. It does not certify end-to-end behavior.

| Area | Evidence | Baseline status and gaps |
| --- | --- | --- |
| Build | pnpm-workspace.yaml, .github/workflows/ci.yml | Workspace and CI exist. Duplicate npm lock. Hosted CI NOT RUN. |
| Public | apps/web/app/page.tsx, lib/portal-messages.ts | English and Hindi guidance, credits and sign-in links. No public tracking, Telugu, metrics or complete information pages. |
| Accounts | backend/app/auth.py, apps/web/app/(auth) | Registration, login, token flows and profile exist. Profile blocked by route guard. SMTP NOT RUN. |
| Citizen | citizen/report and citizen/reports, complaints.py | Submission, idempotency key, location, evidence and timeline present. Reopen calls a staff-only operation. No durable drafts, QR or full feedback journey. |
| GRO | OfficerActionControls.tsx, suggestions.py, assignments.py | Status, queue, matching and work assignment present. Transition rules copied into clients. Priority overrides and complete search coverage NOT RUN. |
| Field | field/page.tsx, assignments.py | Work orders, photos and progress present. Completion returns to review. Directions and device flows NOT RUN. |
| Appeals | models.Role and web layout | Role exists without queue, decision record or access path. |
| Senior | senior.py and senior/page.tsx | Escalations, workload and map UI present. Exactly-once delivery, exports and reminder delivery NOT RUN. |
| Administration | admin.py, categories.py | Teams, users, invites, settings and category editing present. Complaint validation ignores catalog changes. Wards hardcoded. Model status incomplete. |
| AI | ml/metrics.json, ml/field_results.json, ml/indic_metrics.json | Frozen photo backbone and tuned text heads exist. Field gate unmet. Matching, rules, feedback and evidence cues exist. No benchmark for all languages, voice, translation, help or trend forecasting. |
| Responsive | e2e/scroll.spec.ts, apps/mobile/App.tsx | Four web widths covered. Full matrix, native permissions, weak network and PWA NOT RUN. Large role components and inline styling remain. |
| Quality | backend/tests, Dockerfile.render, compose.yaml | Signed URLs, upload checks and some authorization and throttling exist. Full access review, lockout, axe, manual screen reader, 4G, WebKit, Docker Compose and persistence NOT RUN. Render is disposable. |
