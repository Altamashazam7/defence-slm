# Source tracking

Record each dataset or document used by the project in `data/sources.csv`.
Keep one row per source and use the exact column order from the CSV header.

- Use the source's canonical name and URL; do not record credentials or private
  access tokens in the URL.
- Record `download_date` as an ISO date (`YYYY-MM-DD`). Leave it blank if the
  source has not been downloaded yet.
- Copy the applicable licence or terms accurately. If usage terms are unclear,
  record that uncertainty in `notes` and resolve it before using the material.
- Use `notes` for provenance, scope, or other relevant caveats.
- Assign a stable, unique `doc_id` to each document. Keep it consistent across
  derived files so the document's provenance can be traced.
- Do not add a source until its provenance and permitted use have been checked.