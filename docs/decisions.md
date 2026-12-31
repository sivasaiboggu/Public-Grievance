# Engineering decisions · 31 December 2026

- Use main and the FastAPI service. Keep civic-portal separate. Earlier assumptions about mock APIs, absent Git and blocked installs are superseded.
- Keep pnpm as the sole client package manager. Keep model downloads and raw complaints outside Git.
- Preserve human approval. The new external precision and recall gate takes precedence over the earlier validation thresholds. Keyword cues remain available.
- Keep the current Render service disposable. A persistent deployment needs separately provisioned storage and database configuration.

### 31 December 2026 · workflow and recommendations

Existing deadlines survive migration. New road reports default to seven days on a fresh catalog. Match configured wards by longest name, leaving unknown areas unassigned. Use the first closing event for the appeal window and a unique complaint key for appeals. An accepted appeal is the only supported way to reopen a closed case. Keep historical compact and Indic heads offline until the field gate passes. A disabled image pipeline does not prevent rule-based assistance.
