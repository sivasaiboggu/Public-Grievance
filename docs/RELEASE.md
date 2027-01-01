# GrievanceGrid | January 2027 review

## Walkthrough

1. Search the public directory, choose a language and follow a service through sign-in. A valid saved draft takes precedence.
2. File a sample report and keep its acknowledgement. Change the tracking ID during lookup to check that the previous result clears.
3. Compare two reports at one site. Record the officer's rationale for linking them. Keep each report's history and appeal rights.
4. Have a field worker attach evidence. Ask the officer to review it. A completion event alone cannot decide the outcome.
5. Compare the supervisor's report counts with confirmed incidents. Show the forecast only when enough completed days exist.

## Data flow

```mermaid
flowchart TD
  W[Next.js portal] --> A[FastAPI role checks]
  M[Expo mobile client] --> A
  A --> R[Reports and audit history]
  A --> P[Private evidence]
  R --> S[Suggestions and deadlines]
  S --> O[Officer review]
  P --> O
  O --> I[Incident links]
  O --> D[Individual decisions]
  D --> F[Feedback and appeals]
```

## Model cards

| System | Evidence | Intended use and limit |
| --- | --- | --- |
| Local vocabulary | Six language regression cases plus two focused examples | Suggest active categories. Negation, dialect and ambiguity still need human review. |
| IndicBERTv2 | Earlier [GPU report](../ml/indic_colab.json), 59.23% macro F1 | Offline. Export unavailable for independent replay. |
| Word and character SVM | [Ward benchmark](../ml/service_benchmark.json), 57.52% topic macro F1 | Offline. Agency performance differs sharply by class. |
| CLIP candidate | [Internal diagnostics](../ml/scene_search.json) on 236 images | Selection included inspection of test examples. No public use or independent field claim. |
| Weekly demand | [Historical evaluation](../ml/demand.json) on 45 weeks | Exploratory staffing aid. Never score an individual or infer unmet need. |
| Repair comparison | No independently verified pairs supplied | Training blocked. Manual evidence review only. |

## Release checklist

- [x] Verify the handoff patch and scene checksum. Keep experimental weights outside the public release.
- [x] Scope admin feedback, prediction counts and team analytics by jurisdiction.
- [x] Extend language hints and public service search. Complete translation of staff workflows remains open.
- [x] Add [checkpoint recovery](../ml/Recovery.ipynb) and a shared-scene comparison option.
- [ ] Recover MuRIL, EfficientNet, ConvNeXt and ViT metrics and assess export parity.
- [ ] Obtain licensed, independently reviewed field images, duplicate pairs and repair outcomes.
- [ ] Verify Android drafts on hardware, including storage limits and interruption during uploads. Drafts are checked for expiry on restore. No automatic background submission.
- [ ] Validate durable private storage, restore drills and notifications before any real use.
- [ ] Verify the deployed revision in Render. Use fictional reports only.

## Review questions

Why distinguish a report from an incident? Several residents can describe one hazard while each retains a separate outcome. Why keep routing advisory? Historical agency assignments are city-specific and the classifier missed all 26 BCP positives. What would change the release decision? A new, site-disjoint evaluation with documented rights, independent review, per-language results and calibrated abstention.
