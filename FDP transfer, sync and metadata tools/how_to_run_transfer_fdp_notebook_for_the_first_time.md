# How to Run the FDP Notebooks — First-Time Setup Guide

This guide walks you through everything needed to run the FDP notebooks, starting from
a completely fresh machine with nothing installed. Do this once; after that, see the
separate **SOP for Regular Use** for the short version.

There are nine notebook files and one example spreadsheet. All of them share the same
setup — install once, then pick whichever notebook fits the task at hand (see Step 6).

---

## 1. Install Python

**Use Python 3.12** specifically if you'll be using either `create_fdp_metadata.ipynb`
or `create_fdp_metadata_v2.ipynb` (they depend on `pydantic`/`sempyro`, which don't yet
ship prebuilt installers for the very newest Python releases — using 3.12 avoids a
failed install that tries to compile those from source). Python 3.9–3.12 all work fine
for the `transfer_fdp_*` notebooks, which have no such dependency.

**Check if you already have Python 3.12:**
Open a terminal (Mac: Terminal app; Windows: PowerShell or Command Prompt; Linux: your
shell) and run:

```
python3 --version
```

(On Windows, try `py -3.12 --version` to check for a 3.12 install specifically, since
`python3`/`python` may point at a different version.)

- If you see `Python 3.12.x`, you're good — skip to Step 2.
- Otherwise, install it:

**Windows:**
1. Go to https://www.python.org/downloads/release/python-3125/ (or search "Python 3.12
   download") and get the Windows installer. This installs alongside any other Python
   version you already have — it won't replace it.
2. Run it. **Important:** on the first install screen, check the box that says
   "Add python.exe to PATH" before clicking Install.
3. Once installed, open a new PowerShell window and run `py -3.12 --version` to confirm.

**Mac:**
1. Easiest way is via Homebrew. If you don't have Homebrew, install it first:
   ```
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```
2. Then install Python 3.12:
   ```
   brew install python@3.12
   ```
3. Confirm with `python3.12 --version`.

**Linux (Ubuntu/Debian):**
```
sudo apt update
sudo apt install python3.12 python3.12-venv
```
Confirm with `python3.12 --version`.

---

## 2. Create a project folder

Pick or create a folder to keep this project in, e.g.:

```
mkdir fdp-transfer
cd fdp-transfer
```

Copy all the notebook files (and the example spreadsheet) into this folder:

- `transfer_fdp_dataset.ipynb`
- `transfer_fdp_dataset_simple.ipynb`
- `transfer_fdp_catalog.ipynb`
- `transfer_fdp_catalog_simple.ipynb`
- `transfer_fdp_datasets_from_excel.ipynb`
- `transfer_fdp_datasets_from_excel_simple.ipynb`
- `create_fdp_metadata.ipynb`
- `create_fdp_metadata_v2.ipynb`
- `review_sync_changes.py` and `fdp_sync_engine.py` (the sync review app — not a
  notebook, see Step 6 and the SOP document for how to run it)
- `datasets_to_transfer_template.xlsx` (example format for the Excel-driven notebook)

> **Windows tip:** if your folder path contains spaces or special characters (e.g. a
> username like `LucieKulhankova(Health-RI`, or a synced folder path with spaces), wrap
> the whole path in double quotes whenever you `cd` into it in PowerShell:
> `cd "C:\Users\Name(Co\OneDrive - Org\Desktop\fdp-transfer"`. An easy trick: type
> `cd ` then drag the folder from File Explorer into the PowerShell window — it pastes
> the full path already quoted correctly.

---

## 3. Create and activate a virtual environment

A virtual environment keeps this project's Python packages separate from everything
else on your system, so you don't risk breaking other tools. This is optional but
strongly recommended.

**Create it** (run this once, inside your `fdp-transfer` folder):

```
python3.12 -m venv fdp-env
```

(On Windows, use `py -3.12 -m venv fdp-env` — this targets 3.12 specifically even if a
different Python version is your system default.)

This creates a subfolder called `fdp-env` containing an isolated Python install.

**Activate it** (you need to do this every time you open a new terminal to work on
this project):

- **Mac/Linux:**
  ```
  source fdp-env/bin/activate
  ```
- **Windows (PowerShell):**
  ```
  fdp-env\Scripts\Activate.ps1
  ```
  If PowerShell blocks the script with an error like *"running scripts is disabled on
  this system"*, run this once first:
  ```
  Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
  ```
  Confirm with `Y` when prompted, then retry the activation command. If your machine is
  managed by your organization and this is blocked by policy, use Command Prompt
  instead (see below) — it doesn't have this restriction.
- **Windows (Command Prompt):**
  ```
  fdp-env\Scripts\activate.bat
  ```

You'll know it worked because your terminal prompt will now start with `(fdp-env)`.

**To deactivate later** (when you're done working), just run:
```
deactivate
```

---

## 4. Install Jupyter and the notebooks' dependencies

With the virtual environment **activated** (prompt shows `(fdp-env)`), run:

```
pip install jupyter requests rdflib pandas openpyxl sempyro pydantic streamlit
```

This installs:
- **jupyter** — the notebook environment itself
- **requests** — used to make HTTP calls to the FDP REST API
- **rdflib** — used to parse, edit, and serialize the RDF (Turtle) metadata
- **pandas** and **openpyxl** — only needed by the Excel-driven notebooks, to read the
  spreadsheet listing the transfers
- **sempyro** and **pydantic** — only needed by `create_fdp_metadata.ipynb` and
  `create_fdp_metadata_v2.ipynb`, for controlled-vocabulary enums and value validation
- **streamlit** — only needed by `review_sync_changes.py`, the sync review app

Installing everything now means every notebook is ready to go regardless of which one
you end up using. This can take a minute or two. You do **not** need to run the
`%pip install` line inside a notebook itself — you've already installed everything here.

---

## 5. Launch Jupyter

Still inside the activated virtual environment and inside your `fdp-transfer` folder,
run:

```
jupyter notebook
```

This starts a local server and should automatically open a browser tab (usually at
`http://localhost:8888`) showing a file browser. If it doesn't open automatically,
copy the URL printed in the terminal (it includes a security token) and paste it into
your browser.

Leave this terminal window open — closing it shuts down the notebook server.

---

## 6. Choose the right notebook

| Task | Notebook |
|---|---|
| Copy **one dataset** into an existing catalogue, with a pause to review the Turtle before it's sent | `transfer_fdp_dataset.ipynb` |
| Copy **one dataset**, minimal clicking | `transfer_fdp_dataset_simple.ipynb` |
| Copy a **whole catalogue and every dataset in it** into another FDP, step by step | `transfer_fdp_catalog.ipynb` |
| Copy a **whole catalogue and every dataset in it**, minimal clicking | `transfer_fdp_catalog_simple.ipynb` |
| Copy a **list of many datasets** (possibly into different catalogues) driven by an Excel sheet, step by step | `transfer_fdp_datasets_from_excel.ipynb` |
| Same, minimal clicking | `transfer_fdp_datasets_from_excel_simple.ipynb` |
| **Author a new dataset's metadata from scratch** (no existing FDP record to copy), mandatory fields only, fewer cells | `create_fdp_metadata.ipynb` |
| Same, but field-by-field with language tags, recommended properties, controlled-vocabulary pickers, geographic lookups, and SHACL validation | `create_fdp_metadata_v2.ipynb` |
| Apply an **edit** made to an already-transferred catalogue/dataset/distribution to its copy on the other FDP (matches by title, shows exactly what changed field by field, lets you pick which changes to apply; never creates or deletes records) | `review_sync_changes.py` — **not a notebook**, a small web app. Run `streamlit run review_sync_changes.py` instead of opening it in Jupyter. See the SOP document's section 1a for the full walkthrough. |

The `_simple` notebooks and `create_fdp_metadata.ipynb` only have a **handful of cells
to run**. `create_fdp_metadata_v2.ipynb` and the full `transfer_fdp_*` notebooks break
things out into many more cells — one per field/step — so you can see and review each
one; useful the first few times or when troubleshooting.

For the Excel-driven notebook, your spreadsheet needs exactly two columns, headers in
row 1: **Dataset** (source dataset URL) and **FDP** (the target catalogue URL that
dataset should be copied into). See `datasets_to_transfer_template.xlsx` for the exact
format.

Click on the notebook you want in the Jupyter file browser to open it.

---

## 7. Fill in the Inputs cell

Every notebook starts with an **Inputs** cell. Fill in the values relevant to your
notebook:

| Variable | Appears in | What it is |
|---|---|---|
| `SOURCE_DATASET_URL` | dataset notebooks | Persistent URL of the dataset to copy |
| `SOURCE_CATALOG_URL` | catalogue notebooks | Persistent URL of the catalogue to copy (datasets included) |
| `EXCEL_PATH` | Excel notebooks | Path to the `.xlsx` file listing the transfers |
| `TARGET_CATALOG_URL` | dataset notebooks | Persistent URL of the catalogue to copy the dataset into |
| `TARGET_FDP_URL` | catalogue notebooks | **Root URL** of the target FDP (not a catalogue URL) — the new catalogue is created directly under its repository |
| `TARGET_FDP_EMAIL` | all | Your account on the target FDP (needs write access) |
| `PUBLISH_AFTER_CREATE` | all | `True` to publish immediately, `False` to leave as DRAFT |
| `SOURCE_FDP_EMAIL` | all | Only needed if the source record isn't publicly readable (still DRAFT). Leave as `None` otherwise |
| `CARRY_OVER_IDENTIFIER` | all | `True` keeps the source record's own identifier on the copy; `False` (default) overwrites the new record's identifier with its own new URI once created — see note below |

**About `CARRY_OVER_IDENTIFIER`:** some FDP instances (e.g. those using the Health-RI
Core metadata profile) require every record to carry a `dcterms:identifier`, so it's
always kept in the payload used to *create* the record regardless of this setting —
otherwise creation is rejected with a validation error. This setting only controls what
happens *after* creation: whether that identifier is left as the value copied from the
source record, or replaced with the new record's own permanent URL.

To run the cell after editing: click on it, then press **Shift+Enter**.

> **`create_fdp_metadata.ipynb` and `create_fdp_metadata_v2.ipynb` work differently:**
> there's no `Inputs` cell to edit. Instead, every value (URLs, titles, contacts, etc.)
> is typed in response to prompts as you run through the cells — see Step 8.

---

## 8. Run the rest

**If you're using a `_simple` notebook:** there's just one more cell, **Run transfer**.
Click it and press **Shift+Enter**. It installs nothing extra (unless you uncomment the
`%pip install` line), authenticates, does the whole transfer, and prints progress and a
final summary.

**If you're using a full notebook:** work through the remaining cells top to bottom —
click each one, press **Shift+Enter**. What to expect:

- **Setup cell (imports):** no visible output if it succeeds. If you get a
  `ModuleNotFoundError`, Step 4 probably didn't install into the environment Jupyter is
  actually using — see Troubleshooting below.
- **Inner workings cells:** these just define functions. No output expected.
- **First "Run the transfer" cell(s):** authenticate to the target (and, if set, source)
  FDP. A password box appears **inline, right under the cell** via `getpass` — type it
  and press Enter. It's never shown on screen or saved into the notebook file.
- For the single-dataset notebook specifically: after fetching and cleaning the source
  dataset, it **prints the Turtle that will be sent** and pauses there. Read it over —
  check the title/description look right and `dcterms:isPartOf` points at the catalogue
  you intend — before running the final cell that actually creates the record.
- For the catalogue and Excel notebooks: each dataset is transferred independently, so
  if one fails, the rest still proceed, and a summary at the end lists exactly which
  ones failed and why.

**If you're using `create_fdp_metadata.ipynb` or `create_fdp_metadata_v2.ipynb`:** run
each cell in order with **Shift+Enter**. Most cells ask one or more questions right in
the cell's output — type your answer and press Enter to continue. Where a field can
repeat, you'll be asked *"add another?"* after each entry; where a field is optional
(the "recommended" fields in v2), you'll be asked *"add this?"* first. At the end you
can validate the RDF, save it to disk, and/or push it straight to a target FDP.

---

## 9. Shutting down when you're done

- Close the browser tab.
- In the terminal running the Jupyter server, press **Ctrl+C** twice to stop it.
- Run `deactivate` to leave the virtual environment.

Next time you want to run a notebook again, you only need to repeat:
```
cd fdp-transfer
source fdp-env/bin/activate      # or fdp-env\Scripts\activate on Windows
jupyter notebook
```
(No need to reinstall anything — the environment and packages persist.) See the SOP
document for this shortened, day-to-day version of the process.

---

## Troubleshooting

**`ModuleNotFoundError: No module named 'requests'` (or `rdflib`, `pandas`, `openpyxl`, `pydantic`, `sempyro`)**
Jupyter is likely running a different Python than the one where you installed the
packages. Fix: with `fdp-env` activated, run:
```
pip install ipykernel
python -m ipykernel install --user --name=fdp-env
```
Then in Jupyter, go to **Kernel → Change Kernel** and select `fdp-env`.

**`Building wheel for pydantic-core ... error: linker 'link.exe' not found` (or similar
Rust/Cargo compile errors during `pip install`)**
This happens when your Python version is newer than the prebuilt `pydantic-core`
wheels available on PyPI (e.g. Python 3.13/3.14 shortly after release), so pip tries to
compile it from source — which needs Rust and Visual C++ build tools you likely don't
have. Fix: use **Python 3.12** for this project instead (see Step 1), rebuild the
virtual environment with it, and reinstall — Python 3.12 has ready-made wheels for
every package here, so nothing needs to compile.

**PowerShell: `The term '-Remove-item' is not recognized...` or commands run together
on one line don't work**
Run one command per line, and don't put a stray `-` before a cmdlet's name — the dash
only belongs on the cmdlet's *options* (e.g. `Remove-Item -Recurse -Force fdp-env`, not
`-Remove-Item ...`). `deactivate` also takes no arguments; run it alone.

**PowerShell: `The module 'fdp-env' could not be loaded...` when activating**
This means `fdp-env\Scripts\Activate.ps1` doesn't actually exist at that path.
Run `dir` to confirm you're in the right folder and that `fdp-env` is listed, then
`dir fdp-env\Scripts` to confirm `Activate.ps1` is inside it. If either is missing, the
virtual environment wasn't created successfully — re-run the Step 3 creation command
and watch for any error output.

**`RuntimeError: POST .../tokens -> 401: ...` (or similar authentication error)**
Your email/password combination was rejected by that FDP instance. Double-check the
email in `TARGET_FDP_EMAIL` (or `SOURCE_FDP_EMAIL`) and that you typed the password
correctly (remember, it's hidden as you type).

**`RuntimeError: POST .../dataset -> 403: ...` (or `.../catalog -> 403`)**
You're authenticated, but your account doesn't have write access to the target
catalogue (or repository). Ask the FDP administrator to grant you membership/write
permissions there.

**`RuntimeError: POST .../dataset -> 400: ... sh:resultPath dcterms:identifier ... sh:MinCountConstraintComponent ...`**
The target FDP's validation rules require an identifier, and it was missing. This is
already handled in every notebook here (the identifier is kept during creation) — if
you see this error, check you're using one of the notebooks from this set and haven't
manually removed the `# DCTERMS.identifier,` line in `SERVER_MANAGED_PROPERTIES`.

**A description or title comes back with garbled characters (e.g. `Ã¢ÂÂ` instead of an
em dash), or accented letters look wrong**
This was an encoding bug in earlier versions — `requests` was guessing the wrong text
encoding for the FDP's response. Every notebook in this set already fixes this by
setting `response.encoding = "utf-8"` right after every HTTP request. If you still see
mangled text, you're likely running an older copy of the notebook — replace it with the
current version.

**Excel notebook: `ValueError: Excel file is missing expected column(s): ...`**
Your spreadsheet's header row doesn't exactly match `Dataset` and `FDP` (case-sensitive,
no extra spaces). Fix the headers in row 1, or check you're pointing `EXCEL_PATH` at the
right file.

**Excel notebook: `ValueError: Row N in the Excel file is missing a Dataset or FDP value`**
That row has a blank cell in one of the two columns. Fill it in, or delete the row if
it's not meant to be part of the batch.

**PowerShell: `Missing closing ')' in expression` when running `cd <path>`**
Your folder path contains a character PowerShell treats specially, most often
parentheses. Wrap the whole path in double quotes, e.g.
`cd "C:\Users\Name(Co\OneDrive - Org\Desktop\fdp-transfer"`.

**PowerShell: `... cannot be loaded because running scripts is disabled on this system`**
See the note under Step 3 — run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
once, or use Command Prompt instead if that's blocked by an organizational policy.

**Browser doesn't open automatically after `jupyter notebook`**
Copy the full URL (including the `?token=...` part) from the terminal output and
paste it into your browser manually.

**`pip install` fails with a permissions error**
This almost always means the virtual environment isn't actually activated — check
that your terminal prompt starts with `(fdp-env)` before running `pip install` again.
