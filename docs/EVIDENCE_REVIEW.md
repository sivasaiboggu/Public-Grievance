# Private repair review

Use an access-controlled directory outside Git. Require a documented right to use each photograph, opt-in consent, redaction and independent reviewers. Keep the permission records and identity mapping separately. Use pseudonymous IDs and relative image paths. Never send raw photographs or this sheet to the public demo.

Have two reviewers inspect each before and after pair separately, without seeing the other's decision. Check site landmarks and the original reported fault. Record 1 only when both views establish the repair, 0 when the fault demonstrably remains, and unknown for obstructed views, uncertain dates or conflicting perspectives. Do not infer outcomes from ratings, payments or closure. A coordinator combines the independent records into reviews.csv with this header.

```csv
before,after,site_id,split,reviewer_a,reviewer_b,submitter,licensed,consent,redacted,same_site,outcome_a,outcome_b
```

Use yes only for confirmed checks. Keep a site in one split across visits. Use train, validation or test. Run `python ml/review_pairs.py PRIVATE_DIRECTORY` to produce pairs.csv once. The program rejects duplicate pixels, possible cross-site reuse, GPS tags and incomplete folds. Review flagged cases privately. The checks cannot authenticate a photograph, prove consent or detect every transformation. Human review remains mandatory. Archive superseded manifests privately.

Run `python -m unittest discover -s ml -p test_review_pairs.py` for file integrity checks. Test fixtures are excluded from training and evaluation. The paired training script expects the reviewed folder at datasets/resolution. Use a private working copy and verify the folder is ignored before placing any material there.
