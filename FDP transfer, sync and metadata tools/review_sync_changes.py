"""Interactive review tool for syncing edits between two FAIR Data Points.

Run with:
    streamlit run review_sync_changes.py

Fetches a catalogue from a source FDP and its counterpart on a target FDP, matches
datasets (and, optionally, their distributions) between them by title, and shows exactly
what differs -- one record at a time, with a checkbox per changed field so you can choose
exactly which edits to apply. Nothing is written until you click "Apply selected changes".
"""

import requests
import streamlit as st
from rdflib import Graph, URIRef

import fdp_sync_engine as eng

st.set_page_config(page_title="FDP Sync Review", layout="wide")


# --- small helpers ----------------------------------------------------------
#
# Selection state lives in its own plain dict (st.session_state["selection"]), separate
# from the checkboxes' own widget keys. Two different Streamlit quirks have to be
# satisfied at once here:
#
# 1. A widget only honours a pre-set st.session_state value on its *first-ever* render if
#    that value came from an earlier-instantiated widget with the same key -- setting the
#    key directly before that row's checkbox has ever been drawn (e.g. for a dataset the
#    user hasn't opened yet) is silently ignored in favour of the widget's own `value=`
#    default. So for a never-yet-rendered row, `value=is_selected(key)` (recomputed fresh
#    every render from the `selection` dict) is what makes Select all/none take effect the
#    first time that row is shown.
#
# 2. Once a row's checkbox *has* been drawn before, the opposite problem applies: its own
#    persisted state (st.session_state[widget_key]) governs on every later rerun, and the
#    `value=` argument is then ignored -- so a "Select all/none" button also needs to poke
#    st.session_state[widget_key] directly for that row. BUT that direct write is only
#    legal *before* that same widget is (re-)instantiated in the current script run --
#    doing it afterwards (e.g. from a button that's rendered below its own record's
#    checkboxes, as the per-record Select all/none buttons are) raises
#    StreamlitWidgetAlreadyInstantiatedError. So button handlers only ever touch the
#    `selection` dict; a single `sync_widget_states()` pass, called once near the top of
#    each script run -- before ANY checkbox anywhere on the page has been instantiated
#    that run -- pushes pending `selection` changes into any widget key that already
#    exists from an earlier run, which is exactly the safe window for rule 2.

def row_key(record_id, index):
    return f"row::{record_id}::{index}"


def widget_key_of(key):
    return f"widget::{key}"


def get_selection():
    return st.session_state.setdefault("selection", {})


def is_selected(key):
    return get_selection().get(key, True)


def selected_rows(record):
    return [row for i, row in enumerate(record["rows"]) if is_selected(row_key(record["id"], i))]


def set_all(record, value):
    for i in range(len(record["rows"])):
        get_selection()[row_key(record["id"], i)] = value


def sync_widget_states(all_records):
    """Must be called once per script run, before any checkbox widget is instantiated.
    Pushes `selection` dict values into any widget key that already exists (i.e. rows
    whose checkbox was drawn in some earlier run) so a Select all/none button click -- which
    only updates the `selection` dict, since it can't safely touch widget state itself --
    is actually reflected the next time that row's checkbox renders."""
    selection = get_selection()
    for record, _ in all_records:
        for i in range(len(record["rows"])):
            key = row_key(record["id"], i)
            if key not in selection:
                continue
            wkey = widget_key_of(key)
            if wkey in st.session_state and st.session_state[wkey] != selection[key]:
                st.session_state[wkey] = selection[key]


def _on_checkbox_change(key, widget_key):
    get_selection()[key] = st.session_state[widget_key]


def format_value_list(graph, values, emphasised, style):
    if not values:
        return "*(none)*"
    parts = []
    for v in values:
        text = eng.describe_value(graph, v).replace("|", "\\|")
        if v in emphasised:
            text = f"**{text}**" if style == "add" else f"~~{text}~~"
        parts.append(text)
    return "<br>".join(parts)


def render_record_table(record):
    """Renders one checkbox-per-row table for a record. Returns nothing; reads/writes
    st.session_state directly via the checkbox widgets."""
    if not record["rows"]:
        st.caption("No changes.")
        return

    cols = st.columns([0.6, 2.6, 3, 3])
    cols[0].markdown("**Apply?**")
    cols[1].markdown("**Variable**")
    cols[2].markdown("**Current (target)**")
    cols[3].markdown("**New (source)**")

    for i, row in enumerate(record["rows"]):
        key = row_key(record["id"], i)
        widget_key = f"widget::{key}"
        cols = st.columns([0.6, 2.6, 3, 3])
        cols[0].checkbox(
            "apply", key=widget_key, value=is_selected(key), label_visibility="collapsed",
            on_change=_on_checkbox_change, args=(key, widget_key),
        )
        cols[1].markdown(f"`{' → '.join(row['path'])}`")
        current_html = format_value_list(row["target_graph"], row["current"], row["removed"], "remove")
        new_html = format_value_list(row["source_graph"], row["new"], row["added"], "add")
        cols[2].markdown(current_html, unsafe_allow_html=True)
        cols[3].markdown(new_html, unsafe_allow_html=True)

    b1, b2, b3 = st.columns([1, 1, 6])
    if b1.button("Select all", key=f"selall::{record['id']}"):
        set_all(record, True)
        st.rerun()
    if b2.button("Select none", key=f"selnone::{record['id']}"):
        set_all(record, False)
        st.rerun()


# --- unmatched records: create-new or manual-couple ---------------------------

def couple_records(item_a, item_b):
    """item_a/item_b are unmatched items of the same kind, one from each side. Builds a
    real diff record from them (exactly like a normal title-matched pair) and inserts it
    into st.session_state.records -- top-level for a dataset, or as a child of its parent
    dataset record for a distribution -- then removes both from st.session_state.unmatched."""
    src_item, tgt_item = (item_a, item_b) if item_a["side"] == "source" else (item_b, item_a)
    rows = eng.diff_record(src_item["graph"], src_item["uri"], tgt_item["graph"], tgt_item["uri"])
    new_record = {
        "id": str(tgt_item["uri"]), "kind": item_a["kind"],
        "breadcrumb": "📊 Dataset" if item_a["kind"] == "dataset" else "📎 Distribution",
        "name": eng.display_title(tgt_item["graph"], tgt_item["uri"]),
        "source_uri": src_item["uri"], "target_uri": tgt_item["uri"],
        "source_graph": src_item["graph"], "target_graph": tgt_item["graph"],
        "rows": rows, "children": [],
    }
    if item_a["kind"] == "dataset":
        st.session_state.records.append(new_record)
    else:
        parent_target_uri = str(item_a["parent_target_uri"])
        for rec in st.session_state.records:
            if rec["id"] == parent_target_uri:
                rec["children"].append(new_record)
                break
    st.session_state.unmatched = [
        u for u in st.session_state.unmatched if u["uid"] not in (item_a["uid"], item_b["uid"])
    ]


def create_unmatched_record(item, publish, carry_over_identifier):
    """Creates item (which currently exists only on item['side']) as a brand-new record on
    the *other* side, using the credentials/base URL already captured at Fetch & Compare
    time. Returns (new_uri, error) -- error is a user-facing message, or None on success."""
    record_type = item["kind"]  # "dataset" or "distribution" -- also the FDP REST path segment
    if item["side"] == "source":
        base_url = st.session_state.target_base_url
        token = st.session_state.target_token
        parent_uri = item["parent_target_uri"]
    else:
        base_url = st.session_state.get("source_base_url")
        token = st.session_state.get("source_token")
        parent_uri = item["parent_source_uri"]
        if not token:
            return None, (
                "Creating a record on the source FDP needs write credentials for it -- fill "
                "in the Source FDP credentials in the sidebar and click Fetch & Compare again."
            )

    prepared = eng.prepare_record_for_parent(item["graph"], item["uri"], parent_uri)
    new_uri, created_graph = eng.create_record(base_url, token, prepared, record_type)
    if not carry_over_identifier:
        created_graph = eng.update_record_identifier(new_uri, token, created_graph)
    if publish:
        eng.set_record_state(new_uri, token, "PUBLISHED")
    st.session_state.unmatched = [u for u in st.session_state.unmatched if u["uid"] != item["uid"]]
    return new_uri, None


def render_unmatched_item(item):
    other_side = "target" if item["side"] == "source" else "source"
    st.caption(f"Exists only on the **{item['side']}** FDP -- no title match on the {other_side}.")
    parent_note = f"  — distribution of *{item['parent_label']}*" if item["parent_label"] else ""
    st.markdown(f"[{item['name']}]({item['uri']}){parent_note}")
    with st.expander("Show full metadata (Turtle)"):
        st.code(item["graph"].serialize(format="turtle"), language="turtle")

    st.divider()
    st.markdown(f"**Create this {item['kind']} on the {other_side} FDP**")
    st.caption(f"Copies it as a brand-new record under the matching {'catalogue' if item['kind'] == 'dataset' else 'dataset'} on the {other_side}.")
    parent_uri = item["parent_target_uri"] if item["side"] == "source" else item["parent_source_uri"]
    preview = eng.prepare_record_for_parent(item["graph"], item["uri"], parent_uri)
    with st.expander("Preview the Turtle that will be sent"):
        st.code(preview.serialize(format="turtle"), language="turtle")
    if st.button(f"Create on the {other_side} FDP now", key=f"create::{item['uid']}", type="primary"):
        new_uri, error = create_unmatched_record(
            item, st.session_state.get("publish_after_create", False), st.session_state.get("carry_over_identifier", False),
        )
        if error:
            st.error(error)
        else:
            st.success(f"Created at {new_uri}. Run Fetch & Compare again to review/sync it further (e.g. its distributions).")
            st.session_state["pending_page"] = "Overview"
            st.rerun()

    st.divider()
    st.markdown("**Or: this is actually the same record, renamed**")
    candidates = [
        u for u in st.session_state.unmatched
        if u["uid"] != item["uid"] and u["kind"] == item["kind"] and u["side"] != item["side"]
        and (item["kind"] != "distribution" or str(u["parent_target_uri"]) == str(item["parent_target_uri"]))
    ]
    if not candidates:
        st.caption(f"No unmatched {item['kind']}(s) on the other side to couple with right now.")
    else:
        options_map = {f"{c['name']}  ({c['uri']})": c for c in candidates}
        chosen_label = st.selectbox("Couple with:", list(options_map.keys()), key=f"couple_select::{item['uid']}")
        st.caption("Compares the two directly -- you'll then see and choose which fields (including the title) to sync, same as any other record.")
        if st.button("Couple these two and compare them", key=f"couple_btn::{item['uid']}"):
            couple_records(item, options_map[chosen_label])
            st.success("Coupled -- see the new entry on its normal review page (via Overview).")
            st.session_state["pending_page"] = "Overview"
            st.rerun()


# --- sidebar: connect + fetch -----------------------------------------------

with st.sidebar:
    st.header("Connect")
    source_catalog_url = st.text_input("Source catalogue URL", key="source_catalog_url")
    target_catalog_url = st.text_input("Target catalogue URL", key="target_catalog_url")
    target_email = st.text_input("Target FDP email", key="target_email")
    target_password = st.text_input("Target FDP password", type="password", key="target_password")
    with st.expander("Source FDP credentials (needed if source records are DRAFT/private, or to create a new record on the source FDP)"):
        source_email = st.text_input("Source FDP email", key="source_email")
        source_password = st.text_input("Source FDP password", type="password", key="source_password")
    sync_distributions = st.checkbox("Also match & sync distributions", value=True, key="sync_distributions")
    with st.expander("Options for creating new records"):
        publish_after_create = st.checkbox("Publish immediately (otherwise left as DRAFT)", value=False, key="publish_after_create")
        carry_over_identifier = st.checkbox("Keep the original record's identifier (otherwise use its new URI)", value=False, key="carry_over_identifier")
    fetch_clicked = st.button("Fetch & Compare", type="primary")
    st.caption("Passwords are kept only in this app's memory for this run -- never written to disk.")


# --- fetch + build the review plan ------------------------------------------

if fetch_clicked:
    st.session_state.pop("records", None)
    st.session_state.pop("warnings", None)
    st.session_state.pop("unmatched", None)
    st.session_state.pop("fetch_error", None)
    try:
        target_base_url = eng.fdp_base_url(target_catalog_url)
        target_token = eng.get_auth_token(target_base_url, target_email, target_password)

        source_base_url = eng.fdp_base_url(source_catalog_url)
        source_token = None
        if source_email:
            source_token = eng.get_auth_token(source_base_url, source_email, source_password)

        source_catalog_graph, source_catalog_uri = eng.fetch_graph(source_catalog_url, token=source_token)
        target_catalog_graph, target_catalog_uri = eng.fetch_graph(target_catalog_url, token=target_token)

        records = []
        warnings = []
        unmatched = []  # records that exist on only one side -- create-new or couple-manually candidates

        def add_unmatched(kind, side, uri, graph, parent_source_uri, parent_source_graph,
                           parent_target_uri, parent_target_graph, parent_label):
            unmatched.append({
                "uid": f"{kind}::{side}::{uri}",
                "kind": kind, "side": side, "uri": uri, "graph": graph,
                "name": eng.display_title(graph, uri),
                "parent_source_uri": parent_source_uri, "parent_source_graph": parent_source_graph,
                "parent_target_uri": parent_target_uri, "parent_target_graph": parent_target_graph,
                "parent_label": parent_label,
            })

        catalog_rows = eng.diff_record(source_catalog_graph, source_catalog_uri, target_catalog_graph, target_catalog_uri)
        records.append({
            "id": str(target_catalog_uri), "kind": "catalogue", "breadcrumb": "📁 Catalogue",
            "name": eng.display_title(target_catalog_graph, target_catalog_uri) or eng.display_title(source_catalog_graph, source_catalog_uri),
            "source_uri": source_catalog_uri, "target_uri": target_catalog_uri,
            "source_graph": source_catalog_graph, "target_graph": target_catalog_graph,
            "rows": catalog_rows, "children": [],
        })

        source_datasets, _, w1 = eng.index_members_by_title(source_catalog_graph, source_catalog_uri, source_token, "dataset")
        target_datasets, target_dataset_titles, w2 = eng.index_members_by_title(target_catalog_graph, target_catalog_uri, target_token, "dataset")
        for w in (w1, w2):
            if w:
                warnings.append(w)
        dataset_matches, dataset_unmatched, dataset_ambiguous = eng.match_by_title(source_datasets, target_datasets, target_dataset_titles)
        dataset_target_only = eng.unmatched_targets(target_datasets, dataset_matches)

        for uri, graph in dataset_unmatched:
            warnings.append(f"Dataset \"{eng.display_title(graph, uri)}\" ({uri}) has no title match on the target -- see the ❓ Unmatched pages to create it there or couple it with a renamed counterpart.")
            add_unmatched("dataset", "source", uri, graph,
                          source_catalog_uri, source_catalog_graph, target_catalog_uri, target_catalog_graph, None)
        for uri, graph in dataset_target_only:
            warnings.append(f"Dataset \"{eng.display_title(graph, uri)}\" ({uri}) exists on the target but has no title match on the source -- see the ❓ Unmatched pages to create it there or couple it with a renamed counterpart.")
            add_unmatched("dataset", "target", uri, graph,
                          source_catalog_uri, source_catalog_graph, target_catalog_uri, target_catalog_graph, None)
        for uri, graph, candidates in dataset_ambiguous:
            warnings.append(f"Dataset \"{eng.display_title(graph, uri)}\" ({uri}) matches more than one target dataset by title: {', '.join(str(c) for c in candidates)}. Resolve the title clash manually.")

        for source_uri, source_graph, target_uri, target_graph in dataset_matches:
            dataset_rows = eng.diff_record(source_graph, source_uri, target_graph, target_uri)
            dataset_record = {
                "id": str(target_uri), "kind": "dataset", "breadcrumb": "📊 Dataset",
                "name": eng.display_title(target_graph, target_uri),
                "source_uri": source_uri, "target_uri": target_uri,
                "source_graph": source_graph, "target_graph": target_graph,
                "rows": dataset_rows, "children": [],
            }
            records.append(dataset_record)

            if sync_distributions:
                source_dists, _, w3 = eng.index_members_by_title(source_graph, source_uri, source_token, "distribution")
                target_dists, target_dist_titles, w4 = eng.index_members_by_title(target_graph, target_uri, target_token, "distribution")
                for w in (w3, w4):
                    if w:
                        warnings.append(f"[{dataset_record['name']}] {w}")
                dist_matches, dist_unmatched, dist_ambiguous = eng.match_by_title(source_dists, target_dists, target_dist_titles)
                dist_target_only = eng.unmatched_targets(target_dists, dist_matches)
                for d_uri, d_graph in dist_unmatched:
                    warnings.append(f"[{dataset_record['name']}] Distribution \"{eng.display_title(d_graph, d_uri)}\" has no title match on the target -- see the ❓ Unmatched pages.")
                    add_unmatched("distribution", "source", d_uri, d_graph,
                                  source_uri, source_graph, target_uri, target_graph, dataset_record["name"])
                for d_uri, d_graph in dist_target_only:
                    warnings.append(f"[{dataset_record['name']}] Distribution \"{eng.display_title(d_graph, d_uri)}\" exists on the target but has no title match on the source -- see the ❓ Unmatched pages.")
                    add_unmatched("distribution", "target", d_uri, d_graph,
                                  source_uri, source_graph, target_uri, target_graph, dataset_record["name"])
                for d_uri, d_graph, candidates in dist_ambiguous:
                    warnings.append(f"[{dataset_record['name']}] Distribution \"{eng.display_title(d_graph, d_uri)}\" matches more than one target distribution by title -- skipped.")

                for d_source_uri, d_source_graph, d_target_uri, d_target_graph in dist_matches:
                    dist_rows = eng.diff_record(d_source_graph, d_source_uri, d_target_graph, d_target_uri)
                    dataset_record["children"].append({
                        "id": str(d_target_uri), "kind": "distribution", "breadcrumb": "📎 Distribution",
                        "name": eng.display_title(d_target_graph, d_target_uri),
                        "source_uri": d_source_uri, "target_uri": d_target_uri,
                        "source_graph": d_source_graph, "target_graph": d_target_graph,
                        "rows": dist_rows, "children": [],
                    })

        st.session_state.pop("selection", None)  # fresh selection state for this fetch
        st.session_state.records = records
        st.session_state.warnings = warnings
        st.session_state.unmatched = unmatched
        st.session_state.target_token = target_token
        st.session_state.target_base_url = target_base_url
        st.session_state.source_token = source_token
        st.session_state.source_base_url = source_base_url
    except Exception as exc:  # noqa: BLE001 -- show any failure to the user directly
        st.session_state.fetch_error = str(exc)

if st.session_state.get("fetch_error"):
    st.error(f"Couldn't fetch/compare: {st.session_state.fetch_error}")


# --- main area ---------------------------------------------------------------

st.title("Sync Edits Between FAIR Data Points")
st.caption(
    "Matches datasets/distributions between the two catalogues by title, shows exactly what "
    "differs, and only writes the changes you check below to the target FDP."
)

records = st.session_state.get("records")

if not records:
    st.info("Fill in the catalogue URLs and credentials in the sidebar, then click **Fetch & Compare**.")
else:
    # flat list of every record (with parent context for children), building nav options
    all_records = []
    for record in records:
        all_records.append((record, None))
        for child in record["children"]:
            all_records.append((child, record))

    sync_widget_states(all_records)  # before any checkbox below is instantiated this run

    total_changes = sum(len(r["rows"]) for r, _ in all_records)
    total_selected = sum(len(selected_rows(r)) for r, _ in all_records)

    with st.sidebar:
        st.divider()
        st.header("Apply")
        st.metric("Changes found", total_changes)
        st.metric("Currently selected", total_selected)
        c1, c2 = st.columns(2)
        if c1.button("Select all (everywhere)"):
            for r, _ in all_records:
                set_all(r, True)
            st.rerun()
        if c2.button("Select none (everywhere)"):
            for r, _ in all_records:
                set_all(r, False)
            st.rerun()

        apply_clicked = st.button(f"Apply {total_selected} selected change(s)", type="primary", disabled=total_selected == 0)

    if st.session_state.get("warnings"):
        with st.expander(f"⚠️ {len(st.session_state['warnings'])} note(s) from matching", expanded=False):
            for w in st.session_state["warnings"]:
                st.markdown(f"- {w}")

    unmatched = st.session_state.get("unmatched", [])

    options = ["Overview"]
    option_lookup = {"Overview": None}
    for record, parent in all_records:
        n = len(record["rows"])
        if parent is None:
            label = f"{record['breadcrumb']} — {record['name']}  ({n} change{'s' if n != 1 else ''})"
        else:
            label = f"    {record['breadcrumb']} — {record['name']}  (in {parent['name']}, {n} change{'s' if n != 1 else ''})"
        options.append(label)
        option_lookup[label] = {"type": "record", "record": record}
    for item in unmatched:
        icon = "📊" if item["kind"] == "dataset" else "📎"
        where = f" (of {item['parent_label']})" if item["parent_label"] else ""
        label = f"❓ Unmatched {icon} {item['kind'].capitalize()}{where} — {item['name']}  (only on {item['side']})"
        options.append(label)
        option_lookup[label] = {"type": "unmatched", "item": item}

    # Previous/Next step through `options` in order. A button can't just write
    # st.session_state["page_selector"] directly and rerun -- that only works for a button
    # rendered *before* the selectbox is instantiated in a given script run; the
    # bottom-of-page Previous/Next (rendered after the selectbox further down) would hit
    # StreamlitWidgetAlreadyInstantiatedError doing that, same underlying rule as the
    # checkbox fix above. So every nav button (top and bottom) instead writes to a plain,
    # non-widget key ("pending_page") and reruns; this block, which always runs *before*
    # the selectbox below is instantiated, is the one safe place that applies it.
    pending_page = st.session_state.pop("pending_page", None)
    if pending_page is not None and pending_page in options:
        st.session_state["page_selector"] = pending_page

    current_choice = st.session_state.get("page_selector", options[0])
    if current_choice not in options:
        current_choice = options[0]
    current_index = options.index(current_choice)

    def go_to_page(index):
        st.session_state["pending_page"] = options[index]
        st.rerun()

    nav_prev, nav_select, nav_next = st.columns([1, 5, 1])
    if nav_prev.button("← Previous", disabled=current_index == 0, key="nav_prev_top", use_container_width=True):
        go_to_page(current_index - 1)
    if nav_next.button("Next →", disabled=current_index == len(options) - 1, key="nav_next_top", use_container_width=True):
        go_to_page(current_index + 1)
    choice = nav_select.selectbox("Reviewing:", options, key="page_selector", label_visibility="collapsed")
    st.caption(f"Page {current_index + 1} of {len(options)}")
    st.divider()

    if choice == "Overview":
        st.subheader("Overview")
        st.write(f"{len(records)} catalogue/dataset record(s) matched and compared" + (f", {sum(len(r['children']) for r in records)} distribution(s)" if sync_distributions else "") + ".")
        for record, parent in all_records:
            n = len(record["rows"])
            if n:
                where = f" (in {parent['name']})" if parent else ""
                st.markdown(f"- **{record['name']}**{where}: {n} change(s)")
        if not any(len(r["rows"]) for r, _ in all_records):
            st.success("No differences found anywhere.")
        if unmatched:
            st.divider()
            st.markdown(f"**{len(unmatched)} record(s) not found on the other side.** Open one of the ❓ Unmatched pages (via the dropdown or Next) to create it there, or couple it with a renamed counterpart.")
            for item in unmatched:
                where = f" (distribution of {item['parent_label']})" if item["parent_label"] else ""
                st.markdown(f"- **{item['name']}**{where}: only on the *{item['side']}* FDP")
    else:
        entry = option_lookup[choice]
        if entry["type"] == "record":
            record = entry["record"]
            st.subheader(f"{record['breadcrumb']} — [{record['name']}]({record['target_uri']})")
            st.caption(f"source: [{record['source_uri']}]({record['source_uri']})")
            render_record_table(record)
        else:
            item = entry["item"]
            icon = "📊" if item["kind"] == "dataset" else "📎"
            st.subheader(f"❓ Unmatched {icon} {item['kind'].capitalize()} — {item['name']}")
            render_unmatched_item(item)

    st.divider()
    bot_prev, bot_next = st.columns(2)
    if bot_prev.button("← Previous", disabled=current_index == 0, key="nav_prev_bottom", use_container_width=True):
        go_to_page(current_index - 1)
    if bot_next.button("Next →", disabled=current_index == len(options) - 1, key="nav_next_bottom", use_container_width=True):
        go_to_page(current_index + 1)

    # --- apply ---
    if apply_clicked:
        st.divider()
        st.subheader("Applying changes...")
        target_token = st.session_state.target_token
        applied, failed, skipped = [], [], []
        for record, parent in all_records:
            chosen = selected_rows(record)
            if not chosen:
                skipped.append(record)
                continue
            try:
                working_graph = Graph()
                for triple in record["target_graph"]:
                    working_graph.add(triple)
                for row in chosen:
                    eng.apply_row(working_graph, row["source_graph"], row)
                turtle_body = working_graph.serialize(format="turtle")
                response = requests.put(
                    str(record["target_uri"]),
                    data=turtle_body.encode("utf-8"),
                    headers={
                        "Content-Type": "text/turtle",
                        "Accept": "text/turtle",
                        "Authorization": f"Bearer {target_token}",
                    },
                )
                response.encoding = "utf-8"
                eng.raise_for_status(response)
                applied.append((record, len(chosen)))
                st.success(f"Updated {record['breadcrumb']} \"{record['name']}\" ({len(chosen)} field(s)).")
            except Exception as exc:  # noqa: BLE001
                failed.append((record, exc))
                st.error(f"Failed to update {record['breadcrumb']} \"{record['name']}\": {exc}")

        st.markdown(f"**Done.** {len(applied)} record(s) updated, {len(failed)} failed, {len(skipped)} had nothing selected.")
