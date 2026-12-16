# SOP: Transferring FDP Records (Regular Use)

For the one-time setup (installing Python, Jupyter, dependencies), see
**`how_to_run_transfer_fdp_notebook_for_the_first_time.md`**. This document assumes
that's already done and covers the short version for routine transfers.

---

## 1. Pick the right notebook

| You want to... | Use |
|---|---|
| Copy one dataset into a catalogue | `transfer_fdp_dataset_simple.ipynb` |
| Copy a whole catalogue + all its datasets | `transfer_fdp_catalog_simple.ipynb` |
| Copy a list of datasets from a spreadsheet | `transfer_fdp_datasets_from_excel_simple.ipynb` |
| Someone edited a catalogue/dataset/distribution that was already transferred, and you want that edit applied to its copy on the other FDP | `review_sync_changes.py` — a small interactive app, **not** a notebook (see 1a) |

For the Excel option, prepare your spreadsheet first: one sheet, header row with
**Dataset** (source dataset URL) in column A and **FDP** (target catalogue URL) in
column B, one row per transfer.

## 1a. Syncing an edit instead of a first-time transfer

If a record was already transferred once and someone has since edited it in its
*original* FDP (the catalogue, a dataset, or a distribution), don't transfer it again —
that would create a duplicate. Instead use the **Sync Review app** (`review_sync_changes.py`
+ `fdp_sync_engine.py`): give it the same catalogue's URL on both FDPs, and it matches up
each dataset/distribution between them **by title**, shows exactly what changed field by
field, and only writes the boxes you've checked to the target FDP's existing copy when
you click Apply. It never deletes records, and only ever creates one when you explicitly
ask it to on an ❓ Unmatched page (see step 6 below) — a plain edit-sync never creates
anything on its own.

This replaces the older `sync_fdp_edits_simple.ipynb` notebook (still in this folder for
reference, but no longer the recommended way to do this).

**To run it** (one-time: `pip install streamlit` into `fdp-env` first — see the
first-time setup guide):

```
cd fdp-transfer
source fdp-env/bin/activate        # Windows: fdp-env\Scripts\activate
streamlit run review_sync_changes.py
```

This opens a browser tab at `http://localhost:8501`. Then:

1. In the left sidebar, fill in the **source catalogue URL** and **target catalogue
   URL** (the same catalogue, one URL per FDP), your **target FDP email/password**, and
   — only if the source records are DRAFT/private — the source FDP credentials in the
   expander below. Click **Fetch & Compare**.
2. A note box may appear listing anything it couldn't match by title (not transferred
   yet, or an ambiguous title clash) — worth a glance, but it doesn't block review.
3. Use the **"Reviewing:"** dropdown at the top to step through the catalogue, each
   changed dataset, and each changed distribution one at a time. Each row shows one
   specific field that differs (e.g. `dct:creator (Dr. Jane Test) → foaf:mbox`), with
   the current target value and the new source value side by side.
4. Uncheck any row you *don't* want applied (or use **Select all** / **Select none** per
   record, or the sidebar's **Select all/none (everywhere)**).
5. When you're happy with the selection, click **Apply N selected change(s)** in the
   sidebar. Nothing is written to the target FDP before this click.
6. **A dataset or distribution that exists on only one side** (never transferred, or
   deleted/renamed on one FDP since) shows up as its own **❓ Unmatched** page in the
   dropdown, instead of a normal diff. Open one to choose what to do:
   - **Create it on the other FDP** — copies it over as a brand-new record (same
     mechanics as `transfer_fdp_dataset_simple.ipynb`: `PUBLISH_AFTER_CREATE` and
     `CARRY_OVER_IDENTIFIER` are set once in the sidebar's *Options for creating new
     records* and apply to every creation). Works in **either direction** — a
     source-only record can be created on the target (the normal case), and a
     target-only one can be created back on the source (needs source *write*
     credentials filled in too, not just read access).
   - **Couple it with a renamed counterpart** — if the same record was just renamed
     (e.g. "Breast Cancer Data Set" → "Cancer Dataset - Breast"), title-matching alone
     can't find it, so it shows up unmatched on *both* sides. Pick the other side's
     entry from the "Couple with:" dropdown and click **Couple these two and compare
     them** — you'll then get a normal review page for the pair, with the title itself
     showing up as one of the fields you can choose to sync.

   Either action only affects the one record involved; re-run **Fetch & Compare**
   afterwards to pick up anything further (e.g. a newly created dataset's own
   distributions, which won't exist yet right after creation).

Close the browser tab and press **Ctrl+C** in the terminal to stop it when you're done,
same as shutting down Jupyter.

## 2. Start Jupyter

```
cd fdp-transfer
source fdp-env/bin/activate        # Windows: fdp-env\Scripts\activate
jupyter notebook
```

Open the notebook you picked in Step 1.

## 3. Fill in Inputs and run

1. Edit the **Inputs** cell with this transfer's values (source URL(s)/Excel path,
   target URL, your email, `PUBLISH_AFTER_CREATE`, `SOURCE_FDP_EMAIL` if needed,
   `CARRY_OVER_IDENTIFIER` if needed). Run it (**Shift+Enter**).
2. Run the **Run transfer** cell (**Shift+Enter**). Enter your password when prompted —
   it appears inline under the cell and is never saved.
3. Read the printed output as it runs:
   - New record URL(s) as they're created.
   - Any `FAILED` lines, with the reason from the FDP.
   - The final summary line: how many succeeded / failed, and DRAFT vs. published status.

## 4. Check the result

- Open the printed URL(s) in your browser to confirm the record looks right.
- If `PUBLISH_AFTER_CREATE` was `False`, the record(s) are still DRAFT — publish
  manually in the FDP UI when ready, or re-run with `PUBLISH_AFTER_CREATE = True`.
- If anything is in the `FAILED` list, fix the underlying issue (see the Troubleshooting
  section of the first-time guide) and re-run just that transfer — successful rows
  aren't affected by re-running.

## 5. Shut down

- Close the browser tab.
- **Ctrl+C** twice in the terminal to stop the Jupyter server.
- `deactivate` to leave the virtual environment.

---

### Quick reference: Inputs cell fields

| Field | Notes |
|---|---|
| `TARGET_FDP_EMAIL` | Needs write access to the target catalogue/repository |
| `PUBLISH_AFTER_CREATE` | `True` = publish immediately, `False` = leave as DRAFT |
| `SOURCE_FDP_EMAIL` | Leave `None` unless the source record is DRAFT/private |
| `CARRY_OVER_IDENTIFIER` | `True` = keep source's identifier, `False` = use the new record's own URI as identifier (default) |
