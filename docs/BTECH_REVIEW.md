---
marp: true
title: GrievanceGrid | Project review
---

# GrievanceGrid
## One incident can affect many residents

BTech Computer Science and Engineering · IIIT Kottayam

A demonstration of civic reporting, evidence review and accountable decisions.

---

# Two reports, one flooded junction

A resident reports standing water. Another reports an open drain at the same junction. One maintenance visit may address both problems.

- Keep each tracking number and history.
- Let an officer link reports after checking time, distance and description.
- Leave each report open until its outcome is reviewed.

This is a walkthrough scenario. It contributes no training or evaluation labels.

---

# A report's path

1. The resident selects a category, location and optional evidence.
2. FastAPI checks permissions and records the request.
3. A grievance officer considers suggested matches and assigns work.
4. A field worker submits progress and photographs.
5. A reviewer records a decision. The resident can challenge an eligible decision.

**Demo cue** · Use fictional details. Show the public tracking page alongside the signed-in view.

---

# What runs where?

| Component | Responsibility |
| --- | --- |
| Next.js | Public directory, dashboards and evidence review |
| React Native and Expo | Mobile submission and local draft controls |
| FastAPI and SQLAlchemy | Role checks, workflow rules and reporting |
| PostGIS | Spatial integration tests |
| Free Render demo | Temporary storage for sample reports |

See the [architecture diagram](RELEASE.md#data-flow).

---

# Which words describe the problem?

“సాలె వీధిలో గుంతలు మరియు చెత్త” contains both pothole and waste cues. The resident can review the suggestions before submitting.

| Eight-topic benchmark | Macro F1 |
| --- | ---: |
| Frozen baseline | 50.41% |
| Word and character SVM | 57.52% |
| Fine-tuned IndicBERTv2 | 59.23% |

The earlier Bengaluru experiment used 7,934 training, 3,914 validation and 3,227 test descriptions. It cannot establish performance in six languages.

---

# When 91% accuracy hides a failure

Historical department routing classified 3,095 eligible reports. Another 132 fell outside the eligible groups.

- Accuracy reached 91.11%. Always choosing the largest agency gave 82.07%.
- Macro F1 reached 65.14%.
- The model missed all 26 BCP examples.

**Decision** · Keep routing under officer control. Require independent local evaluation before transfer to another city.

---

# What can a photo establish?

| Internal candidate | True positives | Misses | F1 |
| --- | ---: | ---: | ---: |
| Road damage | 69 | 6 | 94.52% |
| Garbage | 118 | 1 | 99.58% |
| Waterlogging | 18 | 1 | 92.31% |
| Open drain | 9 | 2 | 90.00% |

The 236-image set informed model selection. Scores are exploratory. A repair outcome requires separate, independently reviewed, same-site evidence.

---

# Planning for workload

The historical regression used 1,219,536 reports. On 45 held-out weeks its mean absolute error was **676.49 reports**, compared with **766.91** for a four-week average.

A dashboard estimate depends on four complete seven-day windows. Low reporting can conceal unmet demand. The result should inform staffing discussions only.

---

# What remains to prove?

- Test the Android application on hardware with interrupted connectivity.
- Obtain fresh field photos and independent repair outcomes from distinct sites.
- Evaluate all language groups, including mixed-language reports.
- Verify private storage and recovery before any real municipal use.

[Evidence and limits](RESEARCH.md) · [Source register](DATASETS.md) · [Review checklist](RELEASE.md)
