# SOP: HealthDCAT-AP Release 7 Upgrader

`healthdcatap_r7_upgrade.html` — open it directly in a browser (double-click, no server or
install needed). It turns a Health-RI catalogue/dataset/distribution into HealthDCAT-AP
Release 7 compliant Turtle, asking only for what Release 7 adds.

---

## 1. Load a dataset

Pick one:

| Starting point | How |
|---|---|
| You have the 3 TTL files (`catalogue_metadata.ttl`, `dataset_metadata.ttl`, `distribution_metadata.ttl`) | Upload them under **Step 1**, then **Parse & fill in the form** |
| It's already on an FDP | Paste the dataset's record URL under **"Or fetch a dataset directly from a FAIR Data Point"** → **Fetch from FDP**. Leave email/password blank unless it's a DRAFT/private record. Pulls the dataset, its linked distributions where possible, and points the catalogue at the existing one automatically |
| Starting from scratch | Skip Step 1, fill in the form directly |

## 2. Fill in the Release 7 checklist

The pink **HealthDCAT-AP Release 7** box at the top of the Dataset section is what's new —
nothing you import will have these, so fill them in by hand every time:

| Field | Notes |
|---|---|
| Health category | Pick every Art. 51(1)(a)–(q) category that applies (dropdown, + Add another) |
| Contains structured data | Required |
| Contains personal data | Optional but recommended |
| HDAB | Required — for the Netherlands this is HDAB-NL |

The **checklist box** below Step 1 tracks these live — ✓/✗ per field, with a "jump to field" link.

## 3. Check the rest of the form

Everything imported is pre-filled; only fields left blank or flagged red need attention.
Required fields are marked with a red **\***.

## 4. Generate & review

Click **Generate & review RDF** at the bottom. Fixes what's invalid and re-click until it
shows the green "Ready" banner. Review the cards, then the Turtle boxes underneath (each has
its own **Download** button).

## 5. Validate (optional but recommended)

In the **Validate against HealthDCAT-AP (SHACL)** box: click **Copy Turtle & open validator**.
This copies the dataset+distribution Turtle to your clipboard and opens
[the Sciensano SHACL validator](https://healthdcat-validator.sciensano.be/shacl/dcat/upload) —
paste into **Direct input**, choose the profile shown (Public/Restricted/Non-Public, matched to
the access rights you set), click **Validate**.

## 6. Publish

Two independent options, either or both:

| Option | What it needs | What it does |
|---|---|---|
| **Push directly to this FDP** *(experimental)* | Your FDP email + password | Creates the catalogue (if new)/dataset/distribution(s) on the target FDP directly from the page |
| **Push to the EU catalogue via HDAB-NL** *(experimental)* | An `X-API-Key` for `ap.hdab-nl.eu` — not self-service; ask Health-RI's HDAB-NL program (contact: Merlijn van Rijswijk, `info@health-ri.nl`) | Submits to the national dispatcher and polls until SUCCESS/FAILED, per the `Create Dataset.md` workflow |

Otherwise, just use the **Download** buttons and push manually however you normally do.

## 7. Save progress anytime

**Save draft** downloads a JSON snapshot of everything typed so far, however incomplete.
**Load draft** restores it later — use this if you need to stop partway through.

---

### Quick reference

| Button | Does |
|---|---|
| Parse & fill in the form | Reads the 3 uploaded TTL files into the form |
| Fetch from FDP | Pulls one dataset (+ distributions where linked) from a live FDP by URL |
| Generate & review RDF | Validates the form, builds the Turtle, shows the review + download boxes |
| Copy Turtle & open validator | Clipboard + opens the SHACL validator in a new tab |
| Push to FDP / Push to EU catalogue | Sends the generated record(s) live — both experimental, watch the log box for errors |
