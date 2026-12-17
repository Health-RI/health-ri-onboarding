# FDP Transfer & Metadata Tools

Tools for authoring, transferring, and syncing Health-RI FAIR Data Point (FDP) metadata
records (catalogues, datasets, distributions).

## Contents

### Metadata authoring

- **`metadata_builder.html`** — self-contained web page (no install, no server) for
  authoring Health-RI Core-compliant Catalogue/Dataset/Distribution metadata by form,
  validating as you go. Can push directly to an FDP or export Turtle files. See
  `fdp_metadata_builder_sop.md`.
- **`healthdcatap_r7_upgrade.html`** — standalone tool that upgrades existing Health-RI
  metadata (uploaded TTL files, or fetched live from an FDP) to HealthDCAT-AP Release 7
  compliance. See `healthdcatap_r7_upgrade_sop.md`.
- **`catalogue_metadata.ttl`, `dataset_metadata.ttl`, `distribution_metadata.ttl`** —
  sample/test Turtle exports (fictional data) used as example input for the R7 upgrader.
- **`test_draft_prefilled.json`** — fully-populated sample draft for end-to-end testing
  of the metadata builder form.


- **`push_metadata_to_fdp.ipynb`** — companion to the metadata builder; pushes exported
  Turtle files to an FDP.

