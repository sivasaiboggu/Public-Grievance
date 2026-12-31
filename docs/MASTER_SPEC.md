MASTER PROMPT: GrievanceGrid, production-quality civic grievance portal

Read this whole document before acting. Copy it into docs/MASTER_SPEC.md so later sessions can reread it.

1. Role and mission

You are the principal engineer, designer and ML engineer on an existing project: https://github.com/sivasaiboggu/Public-Grievance.git
Turn it into a complete, government-style grievance portal: every feature working end to end, excellent on every screen size, with properly trained and honestly measured AI.

2. Project facts (check them, the code may have moved on)

• apps/web: Next.js 16.5, React 19. apps/mobile: Expo SDK 57. backend: FastAPI, SQLAlchemy, Alembic, Celery. packages/api-client: shared types. ml: training scripts.
• Node 24, pnpm 11.25, Python 3.12 or 3.13.
• Roles in code: citizen, gro (officer), field_officer, supervisor, appellate_officer, admin.
• Statuses: submitted, under_review, in_progress, resolved, rejected.
• Base branch is main. origin/civic-portal is older and diverged: do not merge it, only port what is still useful.

3. Known problems, fix these first

1. AI is off by default (analysis_state = "disabled", citizen_photo_hint_enabled = False), and model files are not all in the repository.
2. appellate_officer exists, but there is no appeal workflow or screen.
3. Docs contradict each other and the code (mock APIs, "no AI", banned features, blocked status).
4. Very large files: officer, admin, senior and field pages, and apps/mobile/App.tsx.
5. Heavy inline style={{}}, which cannot respond to screen size.
6. Kochi area names are hardcoded in backend/app/complaints.py; categories are fixed in an enum although a categories table exists.
7. Status transitions are duplicated in backend and client.
8. Both package-lock.json and pnpm-lock.yaml exist.

4. Operating rules

• Continue from the latest code. Run git status, git log, git fetch --all first and preserve uncommitted work. No rewrite from scratch.
• Priority when instructions conflict: this document, then security and truthfulness, then existing docs.
• Update AGENTS.md and the old docs to match this document. Voice input, translation, a help assistant and exploratory forecasting are now allowed.
• Make reversible decisions yourself and log them in docs/decisions.md. Ask only before destructive, irreversible or paid actions.
• No placeholder buttons, TODO screens, mock APIs or hardcoded statistics.
• Never fabricate a test result, metric, dataset or model. Anything not executed is reported as NOT RUN.
• Database changes go through new Alembic migrations that keep existing data.

5. Execution plan

Work in this order. A phase is finished only when its gate passes. After each: commit and update docs/PROGRESS.md.

Phase 	Work 	Gate
0 	Audit, run everything, write docs/GAP_ANALYSIS.md 	Every feature has a status with evidence
1 	Refactor and fix section 3 	Existing tests still pass
2 	Design system and 3 key screens 	Screenshots reviewed and improved
3 	All screens and workflows 	End-to-end test per role passes
4 	Responsive web and mobile app 	No overflow at any test width
5 	Datasets and training 	docs/DATASETS.md and real metrics
6 	AI integration 	Each AI feature works with and without its model
7 	Security, accessibility, performance, deployment 	Section 12 passes

Do not leave AI until the context is nearly gone. If a session ends, the next one reads docs/PROGRESS.md and continues.

6. Design system

References: GIGW 3.0 (guidelines.india.gov.in) and UX4G (ux4g.gov.in).

Identity: official, calm, clear. Use an original project crest. Never use the State Emblem of India, ministry logos, gov.in claims or anything implying a real government service. Keep a visible "Academic demonstration" notice.

Tokens (one source in a shared package, used by web and mobile):

• Navy #0B3A6F (header, primary), link #14578A, ink #102F50, page #F4F6F8, surface #FFFFFF, border #CBD5E1
• Saffron #E8730C and green #137A3B as thin accents only
• Noto Sans (Latin, Devanagari, Telugu). Body 16px; headings 32, 24, 20
• Spacing on a 4px grid. Corner radius 4 to 8px. Borders rather than shadows
• Light theme plus a high-contrast mode

Shared components: utility bar, header, navigation, breadcrumbs, footer, buttons, form fields with inline errors, stepper, status badge (icon and text), data table, filters, timeline, dialog, toast, skeleton, empty and error states. Build each once and reuse it.

Forbidden: purple or neon gradients, glassmorphism, emoji as icons, oversized rounded cards, decorative animation, stock hero illustrations, fake numbers or testimonials, "AI-powered" slogans.

Self-review: screenshot each screen, list what looks generic, misaligned or crowded, fix it, and screenshot again.

7. Screens

Public

• Home: utility bar (skip link, A- A A+, contrast, language), header, pausable notices, "Lodge a grievance" and "Track status" as the two main actions, four-step process, category grid, live statistics from the database, helpline 112, FAQ, footer
• Track by ID (status and timeline only, no personal data)
• About, Contact, Help, Privacy, Terms, Accessibility statement, Sitemap, Credits
• Sign in, sign up, verify email, forgot and reset password, accept invite

Citizen

• Dashboard with counts and report list
• Lodge grievance stepper: describe, category, photos, location, review, submit, with draft saving
• Report detail: timeline, photos, deadline, reminder, feedback, appeal
• Notifications, profile, printable acknowledgement with QR code

Officer: queue with search, filters, sorting and priority; detail with evidence, suggestions, duplicates, assignment, priority override, status update.
Field worker: today's jobs, map directions, progress, before and after photos.
Appellate officer: appeal queue, case history, uphold or reopen with written reason.
Senior: performance overview, overdue and escalations, map, officer and team workload, reminders, export to CSV and PDF.
Admin: users, invites, roles, teams, categories, wards, deadlines, settings, audit log, model status.

8. Workflow rules

• submitted, under_review, in_progress, resolved or rejected. The server is the only authority; the client reads allowed transitions from it.
• Every change records who, when and why, and notifies the citizen.
• Default deadlines, editable by admin: road damage 7 days, garbage 2, waterlogging 1, manhole 1.
• Overdue reports escalate to the senior authority once per level. Escalation never changes status by itself.
• Appeal: within 15 days of resolved or rejected, one per report. Upheld keeps the status; accepted reopens to under_review.
• Field work completion never closes a report. An officer does.
• Categories come from the database. Add street light, water supply, drainage and public property. Wards are configurable.

9. Responsive and mobile

• Mobile first. Test 320, 360, 375, 390, 412, 430, 768, 1024, 1366, 1920, 2560px, portrait and landscape, and 200% zoom.
• No horizontal scroll or overlap. Touch targets 44px or more. Handle safe areas, notches, dynamic viewport height and the on-screen keyboard.
• Phones: tables become cards, filters open in a sheet, main action stays reachable with the thumb.
• PWA: installable, offline draft, retry without duplicate submission.
• Expo app: Android and iOS, citizen and field worker flows complete, existing officer, senior and admin screens kept working. Camera, location, permission denial and weak network handled.
• All visible text in English, Hindi and Telugu. Check long strings do not break layouts.

10. Data and training

Current state: 5,971 images; only 19 waterlogging and 11 open manhole test positives; no website photo triggered its intended category; text model cannot suggest waterlogging or drain problems.

• Keep current sources. Add RDD2022 (47,420 road images, includes India) and TACO (litter).
• Search Hugging Face, Roboflow Universe, Kaggle, Mendeley, Zenodo and data.gov.in for waterlogging, open manhole, street light, water leak and Indian complaint text.
• docs/DATASETS.md: URL, license, counts, label mapping and known bias for each. Skip unclear licenses. Keep raw data and personal information out of Git.
• Targets: at least 2,000 real positives per image class and 1,000 per text class, plus hard negatives. State every shortfall.
• Synthetic or augmented data is for training only, never validation or test.
• Remove duplicates; split by source and location group.
• Images: compare EfficientNet-B0, ConvNeXt-Tiny and a small vision transformer, multi-label, fine-tuning the backbone in stages. Text: compare the compact model, IndicBERTv2 and MuRIL.
• Augment for blur, night, rain and compression. Handle class imbalance, early stopping, fixed seeds, calibrated per-class thresholds.
• Keep an untouched set of real phone photos and real complaints. Report precision, recall, F1 and confusion matrices per class and language.
• A suggestion goes live only at 85% precision and 80% recall on that set.
• Export to ONNX, verify parity, quantize if it helps, version with checksums, and provide a download script.
• No GPU available: deliver a one-command script plus a Colab notebook, and mark training NOT RUN.

11. AI features

Feature 	Behaviour 	If unavailable
Photo suggestion 	Multiple issues per photo, citizen confirms 	Manual choice
Text suggestion 	English, Hindi, Telugu, code-mixed 	Keywords
Duplicate detection 	Text, image, distance, time; officer decides 	Text and distance
Priority 	Explainable rules with reasons shown 	Deadline order
Voice complaint 	Speech to editable text 	Typing
Translation 	For officers, original always visible 	Original only
Evidence check 	Reused or similar photo cues 	Manual review
Help assistant 	Answers only from portal help content, else refers to contact page 	FAQ search
Hotspots and trend 	Labelled "Exploratory", with parameters 	Plain counts

AI suggests, people decide. No authenticity verdicts, no automatic closing. Prefer free local models; paid APIs only as an optional setting. Enable working features by configuration and show model status to the admin. Collect officer corrections for future retraining.

12. Quality requirements

• Security: server-side authorization on every route with tests for cross-user access, rate limiting, login lockout, upload type and size checks, remove photo metadata after reading location, signed evidence URLs, secure headers, no secrets in Git.
• Accessibility: WCAG 2.1 AA, keyboard only use, screen reader labels, automated axe checks plus a manual pass.
• Performance: first contentful view under 2.5s on a mid-range phone on 4G, lazy-loaded maps and charts, compressed images, pagination and database indexes.
• Tests: unit, API, PostGIS, migration, and Playwright journeys for all six roles in Chromium and WebKit, including overflow checks.
• Deployment: Docker Compose from a clean clone, persistent database and storage, health checks, .env.example, CI green. Real email only when SMTP is configured.

13. Definition of done

• All gates pass and each role completes its journey on phone and desktop.
• README.md covers setup, demo accounts for development only, training and deployment.
• Final report: features completed, test output, model metrics, screenshots, everything NOT RUN, known limits, and the exact manual steps left for me.