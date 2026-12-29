# GrievanceGrid

GrievanceGrid helps residents report a damaged road, dumped waste, standing water or an open manhole. Residents can follow a report from submission to officer review, field work and closure. This is an academic demonstration. It does not send reports to a government office or emergency service.

## How a report moves through the system

1. A resident describes the problem, marks a location and adds a photo if it is safe. The form can suggest categories from a description. English and Hindi guidance is available on the landing page. The resident chooses one issue per report and receives a tracking ID.
2. An officer checks the evidence, reviews possible duplicates and assigns work. Two residents can report the same incident without losing either report.
3. The field team records progress and submits evidence. The system checks for reused photos and flags visually similar before-and-after pairs.
4. An officer reviews the result and updates the resident's timeline. A completed work order alone cannot establish that the problem is resolved.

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

For a populated demonstration, run `python -m app.seed_demo` from `backend` after migration in a disposable development database. This creates sample accounts with public passwords, fictional reports and sample images. Use the development sign-in page to select an account.

SQLite and local evidence storage are the development defaults. The web client forwards API requests to port 8000. For mobile development, configure `EXPO_PUBLIC_API_URL` using [the mobile example](apps/mobile/.env.example) and run `pnpm mobile`.

## Enable local models

After a successful photo-model job, [GitHub Actions](https://github.com/sivasaiboggu/Public-Grievance/actions/workflows/ci.yml) provides a `civic-photo-model` artifact. Extract its two files into `ml_assets/models/` and install `python -m pip install -e './backend[vision,semantic]'` to use that export. Run `python ml/fetch.py` for the text encoder.

For a local build, start with the trained classification heads and compact Bengaluru text model included in the repository. The following commands download the pretrained backbone and multilingual encoder. Model inference runs locally. Use a compatible x86-64 CPU for the quantized MiniLM model.

```sh
# From the repository root with the Python environment active
python -m pip install -r ml/requirements.txt -e './backend[vision,semantic]'
python ml/train_images.py
python ml/fetch.py
cd backend
GG_ANALYSIS_STATE=inline python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Stop the earlier API process before restarting it. The export command rebuilds the ONNX model from saved weights without retraining. The default photo mode is disabled. Use `inline` for a local demo or `enabled` with Redis and a Celery worker for queued jobs. Run the worker from `backend` with `celery -A app.worker.celery_app:celery_app worker --loglevel=INFO`. Set `GG_ML_ASSETS_DIR` to the absolute assets directory when running outside the checkout.

| Feature | What the software actually does |
| --- | --- |
| Photo review | One frozen EfficientNet-B0 backbone feeds four independent binary classifiers. Several issues can be flagged in one image. Missing weights leave manual review available. |
| Text suggestions | A compact classifier trained on Bengaluru reports and multilingual keywords suggest categories. See the [training and validation notes](docs/INDIA_DATA.md). The resident confirms the choice. |
| Duplicate review | MiniLM compares descriptions. Ranking uses text similarity (50%), category (15%), distance (20%) and time (15%). The default threshold is 0.70. Without the encoder, the system uses hashed word and character features. |
| Priority | A rules engine explains the category hazard and deadline pressure. It does not learn from officer ratings. |
| Evidence | Metadata, visual similarity and changes in the selected defect across field photos provide review cues. Neither a hash nor a difference between two photos proves authenticity or successful repair. |

## Training results

The [image manifest](ml/manifest.csv) contains **5,971 usable images** from four collections, including a mix of Pune fieldwork and public images. Of these, 3,583 were used for fitting, 1,194 for validation and 1,194 for testing. Exact duplicates were removed and visually related files were kept together.

| Photo classifier | Positive test images | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| Road damage | 283 | 91.8% | 95.4% | 93.6% |
| Waste | 261 | 97.3% | 95.4% | 96.3% |
| Waterlogging · pilot | 19 | 93.8% | 78.9% | 85.7% |
| Open manhole · experimental | 11 | 88.9% | 72.7% | 80.0% |

**Field checks tell a different story.** None of the four website photos triggered its intended category. The garbage score decreased in three of five published cleanup pairs. Do not use these models to decide that a repair is complete. See the [model card](docs/MODEL_CARD.md) and [raw results](ml/field_results.json).

The text classifiers use 15,217 cleaned Bengaluru descriptions. The compact classifier ships with the API. It suggests roads and waste at its validated thresholds. Residents can still report all four categories, with keyword support in five languages. See [data sources and training instructions](docs/INDIA_DATA.md).

### Optional IndicBERTv2 suggestions

The [tuned parameters](backend/app/ml/indic.npz) cover the final normalization layer and the classification head. The API can use them alongside the compact model. Run the following from the repository root with the Python environment active. The checkpoint download is about 1.1 GB. Restart the API after changing the model directory.

```sh
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e './backend[indic,semantic]'
python ml/fetch.py --indic
export GG_INDIC_DIR="$PWD/datasets/indic"
cd backend
GG_ANALYSIS_STATE=inline python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Leave `GG_INDIC_DIR` unset to use the compact classifier alone. It was faster to train and achieved slightly higher F1 on both supported categories in the [Bengaluru comparison](docs/INDIA_DATA.md). The Hindi examples are smoke tests. We have no language-by-language accuracy estimates.

## Checks

```sh
pnpm -r typecheck
pnpm -r test
pnpm --filter @grievancegrid/web build --webpack
cd backend
python -m pytest -q
ruff check app tests migrations
ruff format --check app tests migrations
```

For browser tests, use a separate migrated database whose name ends in `_test`. Run `python -m tests.seed_e2e` from `backend` against that database, start the API and web app, then run `pnpm e2e:web` from the root. Never seed sample users or fictional predictions into a live database.

## Project layout

| Directory | Responsibility |
| --- | --- |
| [apps/web](apps/web) | Next.js portal and staff workspaces |
| [apps/mobile](apps/mobile) | Expo and React Native client |
| [backend](backend) | FastAPI, SQLAlchemy, migrations and Celery tasks |
| [packages/api-client](packages/api-client) | Shared TypeScript API types and requests |
| [ml](ml) | Data preparation, model fitting, export and verification |

For contributions, read [the engineering guidelines](AGENTS.md) and [contribution guide](CONTRIBUTING.md). Keep resident data, model downloads, credentials and private uploads out of Git.

## Disposable Render demo

Use one **free Docker web service** from the repository root on `main`. Select `Dockerfile.render`, build context `.`, Singapore for an India-based audience and `/api/v1/config` as the HTTP health check. Leave the start command empty. The container starts the API on loopback and exposes the web portal on Render's assigned port. The web server proxies API requests to the local API.

Use fictional information and a unique test password. The demo uses temporary SQLite and local photo storage. Accounts, reports and uploads can disappear when the instance sleeps, restarts or redeploys. No sample staff credentials are created. Email and password recovery are disabled. The service generates a fresh secret at startup unless a private `GG_SECRET_KEY` is supplied.

This small configuration uses the compact text classifier, keyword suggestions and fallback similarity. The larger encoders and photo model are excluded from the image. For a local demonstration with the full models, follow the setup instructions above. Do not accept real municipal complaints on the disposable service.
