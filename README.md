# GrievanceGrid

[Open the demo](https://grievancegrid-demo.onrender.com) · [Phone view](docs/screens/home390.webp) · [Test record](docs/PROGRESS.md) · [Datasets and model results](docs/DATASETS.md)

GrievanceGrid is a student project for reporting and following up on local civic problems. It has no connection to a government department. **Use fictional details and sample photos in the demo.** Its database and uploads can disappear on restart. Email is disabled.

![GrievanceGrid public portal on desktop](docs/screens/home1366.webp)

## What the demo covers

Residents can follow a report from submission to appeal. Officers keep individual reports separate even when they link several reports to one incident. The field team records work and a reviewer decides whether the evidence is sufficient. Supervisors see local workload and deadlines. Administrators can inspect feedback for their own jurisdiction.

The [research and release notes](docs/RELEASE.md) separate measured results from features available in the demo. The screenshots below and in the guide document the earlier interface.

[Project review slides](docs/BTECH_REVIEW.md) · [Colab recovery notebook](ml/Recovery.ipynb)

[Seven-minute project demo](docs/DEMO.md)

## Follow a report

1. Search the service directory in English, Hindi, Telugu, Tamil, Kannada or Malayalam. Choose a service to carry it through sign-in. [Sign in](docs/screens/sign-in390.webp), describe the issue and mark its location. You can opt into saving a draft on your device. Attach photos again after a refresh.
2. Keep the tracking number or scan the receipt QR code. [Public tracking](docs/screens/track390.webp) shows a limited status history. Sign in for case details, reminders and feedback.
3. A grievance officer reviews potential duplicates, sets priority and assigns work. A field officer records progress and adds evidence. The reviewing officer decides whether to close the case.
4. A resident can appeal an eligible decision. An appellate officer records the outcome. Supervisors review performance and export reports. Administrators maintain the service catalog and wards.

## Run locally

Use Python 3.12 or 3.13, Node.js 24 and pnpm 11.25.0. Start from a clean checkout. The commands below use a POSIX shell. On Windows, activate the virtual environment with `.venv\Scripts\Activate.ps1`.

```sh
git clone https://github.com/sivasaiboggu/Public-Grievance.git
cd Public-Grievance
python -m venv .venv
source .venv/bin/activate
python -m pip install -e './backend[dev]'
pnpm install --frozen-lockfile
cd backend
python -m alembic upgrade head
python -m app.cli --email officer@example.com --name "Demo Officer" --role gro
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another terminal, run `pnpm web` from the repository root. Open [the public portal](http://127.0.0.1:3000), create a citizen account and try a report. Use a separate browser profile for the officer account. The [API documentation](http://127.0.0.1:8000/docs) lists the available operations.

### Public citizen demo

Use [sign-in](https://grievancegrid-demo.onrender.com/sign-in) with citizen@grievancegrid.test / Citizen@12345. This opens an isolated temporary citizen session. Register separately to return to reports while the database lasts. Staff credentials below are local only.

Start with a title and description. A single active keyword match fills the category. Choose a service manually to override detection. On the location step, previously granted GPS access places one pin. Otherwise use the location button, tap the map or enter coordinates. Address lookup is optional and sends the selected place or coordinates to OpenStreetMap. A directory link supplies a fallback. Photo rules still apply.

### Portal guide and staff practice

Open Ask Grid Guide to search portal guidance conversationally. The browser scores terms using TF-IDF similarity, with an unknown-question fallback. No provider key or external chat service is used. The report editor can mask possible contact details and check image size, brightness and contrast. Inspect the result yourself before submitting.

On the Render sign-in screen, choose Sample sign-in details. The officer, field, senior, appeals and admin combinations below open five different workspaces with a shared set of fictional cases. Assign a case, switch to Field officer to record a visit, then return to Grievance officer to review it. Supervisors follow up on overdue cases, appellate officers review objections and administrators configure routing and deadlines. Changes survive refresh in the same tab until practice sign-out. These aliases never issue staff tokens and cannot access citizen records. Real staff workflows require provisioned accounts.

### Local demo accounts

For sample reports, run `python -m app.seed_demo` from `backend` after migration on a disposable development database. These passwords are public. Never seed a shared deployment.

| Role | Email | Password |
| --- | --- | --- |
| Resident | citizen@grievancegrid.test | Citizen@12345 |
| Grievance officer | officer@grievancegrid.test | Officer@12345 |
| Field officer | field@grievancegrid.test | Field@12345 |
| Supervisor | senior@grievancegrid.test | Senior@12345 |
| Appellate officer | appeals@grievancegrid.test | Appeals@12345 |
| Administrator | admin@grievancegrid.test | Admin@12345 |

SQLite and local evidence storage are the development defaults. For Expo, configure `EXPO_PUBLIC_API_URL` using the [mobile example](apps/mobile/.env.example) and run `pnpm mobile`.

## What the software can recommend

The default form uses keyword hints. Possible duplicate reports are ranked by text similarity, category, distance and time. Similar evidence can strengthen a nearby match. Local MiniLM embeddings are optional. Photo reuse and metadata checks can flag evidence for review. None of these checks establishes that a repair happened.

The [latest research report](docs/RESEARCH.md) covers the new scene classifier, 4,598 additional Indian street photos and 1,316,505 Bengaluru municipal records. The trained scene model recognized three website examples. A separate review cue flagged the fourth, an open manhole, for inspection. We also [audited 230,383 Bengaluru works bills and tenders](docs/RESEARCH.md#municipal-works-and-pothole-locations) without treating payments as proof of repair. [Local setup](docs/RESEARCH.md#local-review) keeps the experiment separate from public reporting. The previous [EfficientNet and text benchmarks](docs/DATASETS.md) remain reproducible.

The [Colab notebook](https://colab.research.google.com/github/sivasaiboggu/Public-Grievance/blob/main/ml/GrievanceGrid.ipynb) ran on a free Tesla T4. [Fine-tuned IndicBERTv2](docs/RESEARCH.md#held-out-ward-results) achieved 59.23% macro F1 on 3,227 held-out complaints. Waterlogging and open drains remain weak, so the model stays offline. A separate training path requires independently reviewed before-and-after photos. A resident rating alone cannot verify a repair.

## Test and deploy

Run `python -m pytest -q` inside `backend`. From the root run `pnpm -r typecheck`, `pnpm -r test` and `pnpm --filter @grievancegrid/web build --webpack`. The [CI workflow](.github/workflows/ci.yml) shows the PostGIS setup and browser test seed. Use a dedicated test database.

For local Docker Compose, set a random URL-safe `GG_DB_PASSWORD` in an untracked root `.env` and run `docker compose up --build`. Database and evidence use named volumes. Check API readiness at `http://localhost:8000/ready`.

The free Render demo uses [Dockerfile.render](Dockerfile.render) on main with health path `/api/v1/config`. It serves the Next.js portal and FastAPI on one origin. Deploy manually from Render after checking the commit. For a lasting deployment, configure a persistent PostGIS database, private evidence storage, a stable secret, backups and an SMTP provider. Verify restoration, permissions and delivery before accepting real reports.

See [progress and outstanding checks](docs/PROGRESS.md) and [design decisions](docs/decisions.md).
