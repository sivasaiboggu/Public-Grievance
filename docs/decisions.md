# Engineering decisions · 31 December 2026

- Use main and the FastAPI service. Keep civic-portal separate. Earlier assumptions about mock APIs, absent Git and blocked installs are superseded.
- Keep pnpm as the sole client package manager. Keep model downloads and raw complaints outside Git.
- Preserve human approval. The new external precision and recall gate takes precedence over the earlier validation thresholds. Keyword cues remain available.
- Keep the current Render service disposable. A persistent deployment needs separately provisioned storage and database configuration.
