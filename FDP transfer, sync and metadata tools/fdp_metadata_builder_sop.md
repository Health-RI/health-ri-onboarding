# SOP: Creating and Publishing FDP Metadata with the Metadata Builder

**Tool:** `metadata_builder.html`
**Companion (optional):** `push_metadata_to_fdp.ipynb`
**Audience:** Data stewards / data managers creating Catalogue, Dataset, and Distribution records on a Health-RI FAIR Data Point (FDP)

---

## 1. What this tool does

The Metadata Builder is a single, self-contained web page that lets you author Health-RI Core-compliant metadata for a **Catalogue**, a **Dataset**, and any number of **Distributions**, without writing RDF/Turtle by hand. It validates what you enter as you go, and can either:

- **Push the records directly to an FDP** from the page itself, or
- **Download Turtle files** to push later via the companion notebook.

No data leaves your machine except when you explicitly generate/push — filling in the form does not contact any server.

---

## 2. Before you start

- **Use a current copy of the file.** This is a static HTML file with no auto-update mechanism. If you keep a browser tab open across multiple sessions, or reopen an old downloaded copy, you will not have the latest fixes. **Always fully close the tab and open a freshly downloaded `metadata_builder.html` when starting new work**, especially after being told a new version is available.
- **Have your FDP credentials ready**: the email and password for the target FDP account (needed only at the very end, for pushing).
- **Know your target FDP**: its base URL (e.g. `https://fdp-acc.healthdata.nl`), and whether you're creating a **new catalogue** or adding to an **existing one** (in which case you need that catalogue's URL).
- **Decide your push method in advance** (see Section 6) — this doesn't affect how you fill in the form, but it's worth knowing whether you'll push directly or use the notebook.

---

## 3. Workflow overview

```
Open metadata_builder.html
        │
        ▼
Fill in Catalogue (new or existing) ──► Fill in Dataset ──► Add Distribution(s), Attribution(s), etc. (optional)
        │
        ▼
Click "Generate & review RDF"
        │
        ├── Errors found ──► fields are outlined in red ──► fix and regenerate
        │
        ▼
Review the plain-English summary + Turtle output
        │
        ├── Option A: "Push to FDP" panel (in-page)
        │
        └── Option B: Download .ttl file(s) ──► run push_metadata_to_fdp.ipynb
```

You can pause and resume at any point using **Save draft** / **Load draft** — see Section 4.7.

---

## 4. Filling in the form

### 4.1 Save / Load draft

At the top of the page:

- **Save draft** downloads a JSON snapshot of everything you've entered so far, complete or not. Use this any time you need to stop partway through.
- **Load draft** restores a previously saved snapshot, including every field, checkbox, and repeated entry (creators, distributions, etc.).

This is a working-progress file, not the final metadata — it does not need to be valid or complete to save.

### 4.2 Catalogue

Choose one:

- **Create a new catalogue** — you'll need the target FDP's base URL, plus title, description, contact point, and publisher at minimum.
- **Use an existing catalogue** — you'll need that catalogue's own URL. The dataset will be linked into it directly; none of the catalogue fields apply.

### 4.3 Dataset — required fields

Title, description, contact point, publisher, creator(s), access rights, applicable legislation, keyword(s), theme(s), and an identifier (either one you already have, e.g. a DOI, or let the FDP assign one).

If you ticked "same as catalogue" for contact/publisher/creator, those fields are skipped here and copied automatically at generation time.

### 4.4 Dataset — recommended fields

All optional, each behind its own "Add ..." checkbox: language, landing page, documentation, related publications, geographic and temporal coverage, population details, health-specific fields (code values, coding system, health theme), retention period, status, version, and more. Nothing here is required to generate valid output — add only what you have.

### 4.5 Qualified Attribution, Qualified Relation, Quality Annotation

Optional, dataset-level only (not available on the catalogue):

- **Qualified Attribution** — credit a specific agent with a specific role (e.g. a Principal Investigator or a Funder). Role is chosen from a combined **ISO 19115 CI_RoleCode** / **CRediT Taxonomy** list, or "Other" for any other role IRI.
- **Qualified Relation** — link this dataset to *another resource* (not an agent), e.g. "is a new version of" another dataset. Role is chosen from the **IANA Link Relations** list, or "Other" (e.g. for an ISO DS_AssociationTypeCode IRI).
- **Quality Annotation** — a free-text note about metadata quality or how it was checked.

### 4.6 Distribution(s)

Add as many as needed. Each one is its own record (a downloadable file, an API endpoint, etc.) with its own required fields — **Access URL, Byte size, Format, License, Rights, and Title** — plus optional details (description, checksum, retention period, applicable legislation, and more).

### 4.7 Filenames

When you download a Turtle file, you can rename it before saving — the field is pre-filled with a sensible default (`catalogue_metadata.ttl`, `dataset_metadata.ttl`, `distribution_metadata.ttl`).

---

## 5. Generate & review

Click **Generate & review RDF** at any point.

- **If something required is missing or invalid**, a banner lists every problem in plain English, and **the specific field(s) at fault are outlined in red** directly on the page — not just the general area, the exact field (e.g. only the "Rights" field on a distribution, not the whole distribution).
- **If everything checks out**, you'll see a plain-English review of exactly what will be created (catalogue, dataset, and each distribution as separate cards), followed by the raw Turtle and the options described in Section 6.

Fixing one field and clicking Generate again only re-checks and re-highlights what's still wrong — fields you've already fixed clear their red outline.

> **Note:** this validation checks the form's own required fields and formats. It is not the same as the FDP's own SHACL validation, which can catch additional issues (see Section 7).

---

## 6. Getting the metadata onto the FDP

### Option A — Push directly from the page (recommended when available)

After generating, a **"Push directly to this FDP (experimental)"** panel appears. Enter your FDP email and password, choose whether to publish immediately or leave as draft, and click **Push to FDP**.

This creates the catalogue (if new), then the dataset, then each distribution in the correct order, live in the log shown on the page. If the FDP rejects something, the panel shows a readable SHACL error instead of a raw dump.

**This depends on the target FDP allowing direct browser requests (a policy called CORS).** It's confirmed to work against `fdp-acc.healthdata.nl`. If you use it against a different FDP and it fails outright (not a validation error, but the request never completing), fall back to Option B.

Nothing is stored by this page; your password is used only for that one request.

### Option B — Download and use the companion notebook

Click the **Download** button under each Turtle box (Catalogue / Dataset / Distribution(s), as applicable), then run `push_metadata_to_fdp.ipynb`:

1. Place the downloaded `.ttl` file(s) in the same folder as the notebook.
2. Run the **Setup** cell, then the **Push** cell.
3. Answer the two prompts (publish now or leave as draft; your FDP email), then enter your password when asked (never written to the notebook file).

The notebook creates records in the same order as Option A, and prints the same kind of readable error if something is rejected.

---

## 7. Troubleshooting

| Symptom | Likely cause | What to do |
|---|---|---|
| Same problem keeps recurring after I was told it was fixed | Stale browser tab / old downloaded copy | Fully close the tab, download the current `metadata_builder.html` again, open it fresh |
| "Push to FDP" fails immediately, no error detail | CORS block on that FDP | Use the companion notebook (Option B) instead |
| A field I filled in shows a raw SHACL error mentioning `xsd:dateTime`, `xsd:nonNegativeInteger`, or similar | A datatype mismatch specific to Health-RI's shapes | Should already be handled by the tool for known fields — if you see this, note the exact field and error and report it |
| "Parent is not of type ...MetadataService" when creating a catalogue | Trailing slash on the target FDP URL | The tool strips this automatically on blur, but double-check the URL field has no `/` at the end |
| A distribution's status value is rejected | Distribution uses a different, smaller status vocabulary than the dataset | Use the Status dropdown inside the distribution card, not a value copied from elsewhere |
| I don't know which vocabulary a dropdown uses | — | Each field's help text names the source vocabulary, and links to it where applicable |

---

## 8. Quick reference — controlled vocabularies used

| Field | Vocabulary |
|---|---|
| Access rights | EU Publications Office `access-right` |
| Theme(s) | EU Data Theme Vocabulary |
| License | DCAT-AP NL licence list |
| Type (Catalogue/Dataset) | EU Publications Office `dataset-type` |
| Publisher type | ADMS-AP Publisher Type |
| Status (Dataset) | EU Publications Office `dataset-status` |
| Status (Distribution) | EU Publications Office `distribution-status` *(different from Dataset status)* |
| Update frequency | Dublin Core Collection Description Frequency |
| Format / Compression / Packaging | EU Publications Office `file-type` |
| Checksum algorithm | SPDX terms |
| Attribution role | ISO 19115 CI_RoleCode **and** CRediT Taxonomy (combined) |
| Relation role | IANA Link Relations |
| Country / Region | EU Publications Office `country` / `place` (plus GeoNames, CBS for local detail) |
| Language | EU Publications Office `language` |

---

*This document describes the tool as of the version distributed alongside it. If the tool is updated, ask for this SOP to be refreshed to match.*
