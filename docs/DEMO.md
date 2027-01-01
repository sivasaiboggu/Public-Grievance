# GrievanceGrid review walkthrough

## Before the presentation

Open [the public portal](https://grievancegrid-demo.onrender.com) a minute early so the free service can wake up. Use fictional data. It can disappear after inactivity or deployment. Keep the [local role accounts](../README.md#local-demo-accounts) in separate browser profiles on a disposable development database. Run the migrations and seed command in the README before the session. Never enter the local staff credentials on the public website.

## Seven-minute demonstration

| Time | What to show | What to say |
| --- | --- | --- |
| 0–1 | Language, text size, contrast and service search | A resident can find the right department's service without knowing its internal category code. The target is a service deadline, never a guaranteed repair date. |
| 1–2 | Citizen account and new report | Use “Pothole beside the library” and “There is a deep pothole near the library entrance. Rainwater collects in it and pedestrians have to step into the road.” Choose the road category and a fictional demonstration location. |
| 2–3 | Submit once and save the reference | Open tracking in a private window. Show the limited status history and switch languages. Open the signed-in record for further details. |
| 3–4 | Switch to the local officer and a local report | Point out the evidence, priority and target. If another report matches, explain how an officer reviews the relationship. Each resident keeps an individual case. |
| 4–5 | Assignment and field progress | Select an available team. Record progress from the field account. A reviewer decides whether evidence is sufficient for closure. |
| 5–6 | Supervisor and appellate officer | Compare deadline counts with report totals. The forecast needs sufficient history. Use an eligible appeal or explain the empty state. |
| 6–7 | Administrator and research | Review feature availability and feedback. Explain one failed class and why human decisions remain necessary. |

## Questions to prepare for

**Can the system confirm repairs from a photograph?** No. The private review process requires independent same-site outcomes. Public photo suggestions are disabled.

**How much data was actually used?** The [dataset register](DATASETS.md) documents 15,075 retained Bengaluru descriptions and 3,993 images in the expanded image experiment. The shared comparison uses a subset of 1,238 images. The [demand study](../ml/demand.json) used 1,219,536 reports. Financial records are separate context.

**Why avoid automatic routing?** The [historical agency benchmark](../ml/service_benchmark.json) scored 91.11% accuracy but missed every BCP positive. The Bengaluru labels do not establish performance in Kochi.

**Which evidence can be shown offline?** Use the [review slides](BTECH_REVIEW.md), [research results](RESEARCH.md) and [model cards](RELEASE.md). Show recorded metrics as past experiments. Never describe an offline model as a live decision.
