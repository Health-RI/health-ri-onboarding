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

### Transferring records between FDPs

- **`transfer_fdp_dataset_simple.ipynb`** — copy one dataset into a catalogue.
- **`transfer_fdp_catalog_simple.ipynb`** — copy a whole catalogue and all its datasets.
- **`transfer_fdp_datasets_from_excel_simple.ipynb`** — copy a list of datasets from a
  spreadsheet (see `datasets_to_transfer_template.xlsx`).
- **`push_metadata_to_fdp.ipynb`** — companion to the metadata builder; pushes exported
  Turtle files to an FDP.
- **`datasets_to_transfer_template.xlsx`** — template spreadsheet for the Excel-driven
  transfer notebook.

### Syncing edits after a transfer

- **`review_sync_changes.py`** + **`fdp_sync_engine.py`** — interactive Streamlit app
  that compares a catalogue across two FDPs, shows field-by-field differences, and
  applies only the changes you approve to the target. Never deletes records, and only
  ever creates one on explicit request. This is the current, recommended way to sync
  edits (see `fdp_transfer_sop.md`, section 1a).
- **`sync_fdp_edits_simple.ipynb`** — older notebook-based approach to the same task,
  kept for reference; superseded by the app above.

### Reference PDFs

- **`Create Dataset.pdf`, `Delete Dataset.pdf`** — walkthroughs of the FDP web UI for
  creating/deleting a dataset record.

### Setup guides

- **`how_to_run_transfer_fdp_notebook_for_the_first_time.md`** — one-time environment
  setup (Python, Jupyter, dependencies) for the notebooks in this repo.
- **`fdp_transfer_sop.md`** — day-to-day guide once set up: which notebook/tool to use
  for which task.

> Note: the first-time setup guide currently references two notebooks
> (`create_fdp_metadata.ipynb`, `create_fdp_metadata_v2.ipynb`) that are no longer in
> this folder — they look to have been superseded by `metadata_builder.html`. Worth a
> pass to update that guide.

## Setup

See `how_to_run_transfer_fdp_notebook_for_the_first_time.md` for one-time environment
setup, then `fdp_transfer_sop.md` for day-to-day use. The local virtual environment
(`fdp-env/`) is not tracked in this repo — recreate it locally by following the setup
guide.

## Related

`catalogue-kpi/` lives in this same folder but is a separate project (Health-RI
catalogue KPI reporting) with its own git repository — it is not part of this repo.
