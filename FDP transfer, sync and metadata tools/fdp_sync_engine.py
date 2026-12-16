"""Shared diff/sync engine for comparing and syncing FDP records between two FAIR Data
Points. Used by review_sync_changes.py (the Streamlit review app). Kept dependency-free
beyond requests+rdflib, matching the style of the existing transfer_fdp_*.ipynb notebooks.
"""

import unicodedata
from collections import Counter, defaultdict
from urllib.parse import urlparse

import requests
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, FOAF, XSD

LDP = Namespace("http://www.w3.org/ns/ldp#")
DCAT = Namespace("http://www.w3.org/ns/dcat#")
VCARD = Namespace("http://www.w3.org/2006/vcard/ns#")

# --- basic FDP REST helpers (same as the transfer_fdp_* notebooks) ---------

def fdp_base_url(url):
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def raise_for_status(response):
    if response.ok:
        return
    detail = response.text
    try:
        payload = response.json()
        detail = payload.get("message") or payload.get("error") or detail
    except ValueError:
        pass
    raise RuntimeError(f"{response.request.method} {response.url} -> {response.status_code}: {detail}")


def get_auth_token(base_url, email, password):
    response = requests.post(f"{base_url}/tokens", json={"email": email, "password": password})
    response.encoding = "utf-8"
    raise_for_status(response)
    return response.json()["token"]


def fetch_graph(url, token=None):
    """Fetches url and parses it as turtle. Returns (graph, resolved_uri) -- resolved_uri
    is the *actual* URL the server answered at (after following any redirect), used as the
    subject URI for containment lookups so a trailing-slash or http->https redirect on the
    FDP's side doesn't silently break matching."""
    headers = {"Accept": "text/turtle"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = requests.get(url, headers=headers)
    response.encoding = "utf-8"  # text/turtle is UTF-8; don't let requests guess Latin-1
    raise_for_status(response)
    graph = Graph()
    graph.parse(data=response.text, format="turtle")
    return graph, URIRef(response.url)


# Different FDP deployments/versions expose a container's members under different
# predicates -- some as plain LDP containment, some as the standard DCAT relation. Check
# all of them and take the union, so this works regardless of which one a given FDP uses.
CONTAINMENT_PREDICATES = [LDP.contains, DCAT.dataset, DCAT.distribution]


def list_member_uris(graph, container_uri):
    found, seen = [], set()
    for predicate in CONTAINMENT_PREDICATES:
        for obj in graph.objects(subject=container_uri, predicate=predicate):
            if obj not in seen:
                seen.add(obj)
                found.append(obj)
    return found


def concise_bounded_description(graph, subject):
    cbd = Graph()
    to_visit = [subject]
    visited = set()
    while to_visit:
        node = to_visit.pop()
        if node in visited:
            continue
        visited.add(node)
        for predicate, obj in graph.predicate_objects(subject=node):
            cbd.add((node, predicate, obj))
            if isinstance(obj, BNode) and obj not in visited:
                to_visit.append(obj)
    return cbd


SERVER_MANAGED_PROPERTIES = [
    # DCTERMS.identifier,  # excluded separately below -- expected to differ by design
    DCTERMS.issued,
    DCTERMS.modified,
    DCTERMS.conformsTo,
    URIRef("https://w3id.org/fdp/fdp-o#metadataIdentifier"),
    URIRef("https://w3id.org/fdp/fdp-o#metadataIssued"),
    URIRef("https://w3id.org/fdp/fdp-o#metadataModified"),
    URIRef("http://semanticscience.org/resource/SIO_000628"),  # FAIR metrics
    URIRef("http://www.w3.org/2000/01/rdf-schema#label"),
]

# Properties that are *expected* to differ between the two FDPs by design (they describe a
# record's place/identity within its own FDP, not its actual content) or that describe
# catalogue/dataset membership (handled separately by the title-matching below, not as a
# literal field) -- these are never reported or synced as an "edit".
IGNORED_PROPERTIES = set(SERVER_MANAGED_PROPERTIES) | {
    DCTERMS.isPartOf,
    DCTERMS.identifier,
} | set(CONTAINMENT_PREDICATES)

# Common vocabulary prefixes used in this metadata model, purely for display.
PREFIXES = {
    "http://purl.org/dc/terms/": "dct",
    "http://www.w3.org/ns/dcat#": "dcat",
    "http://xmlns.com/foaf/0.1/": "foaf",
    "http://www.w3.org/2006/vcard/ns#": "vcard",
    "http://data.europa.eu/r5r/": "dcatap",
    "http://www.w3.org/ns/adms#": "adms",
    "http://healthdataportal.eu/ns/health#": "healthdcatap",
    "http://www.w3.org/ns/prov#": "prov",
    "http://www.w3.org/ns/dqv#": "dqv",
    "http://spdx.org/rdf/terms#": "spdx",
    "http://www.w3.org/2004/02/skos/core#": "skos",
    "http://www.w3.org/2000/01/rdf-schema#": "rdfs",
}


def qname(predicate):
    uri = str(predicate)
    for namespace, prefix in PREFIXES.items():
        if uri.startswith(namespace):
            return f"{prefix}:{uri[len(namespace):]}"
    return uri.rsplit("#", 1)[-1].rsplit("/", 1)[-1]


# --- content-based value comparison, tolerant of harmless RDF round-trip noise ---------

def _normalized_literal_key(node):
    text = str(node).replace("\r\n", "\n").strip()
    text = unicodedata.normalize("NFC", text)
    # RDF 1.1: an untyped literal and one explicitly typed xsd:string carry the same
    # value -- some triple stores add the explicit datatype back on read. Treat them the
    # same so that round-trip alone never shows up as a false "change".
    datatype = node.datatype
    datatype_key = None if datatype in (None, XSD.string) else str(datatype)
    language = (node.language or "").lower()
    return (text, datatype_key, language)


def canon_value(graph, node, _depth=0, _max_depth=6):
    """A hashable, content-based fingerprint for an RDF value, tolerant of blank-node
    identity (arbitrary per parse) and of harmless literal round-trip differences
    (implicit vs explicit xsd:string, incidental surrounding whitespace, line-ending
    style, unicode normalization form, language-tag case)."""
    if isinstance(node, Literal):
        return ("L",) + _normalized_literal_key(node)
    if isinstance(node, BNode):
        if _depth >= _max_depth:
            return ("B", "max-depth-reached")
        children = tuple(sorted(
            (str(p), canon_value(graph, o, _depth + 1, _max_depth))
            for p, o in graph.predicate_objects(node)
        ))
        return ("B", children)
    return ("U", str(node))  # URIRef


# --- identity-based pairing of blank-node structures (e.g. multiple creators) ---------

# Preference order for the stable *matching* key (identifier first -- most reliable/
# unique for pairing the "same" agent across two independently-run FDPs) vs. the
# human-readable *display* label (a name reads far better than an ORCID URL).
MATCH_KEY_PREDICATES = [DCTERMS.identifier, FOAF.name, VCARD.fn, DCTERMS.title]
LABEL_KEY_PREDICATES = [FOAF.name, VCARD.fn, DCTERMS.title, DCTERMS.identifier]


def _first_value(graph, node, predicates):
    for predicate in predicates:
        value = next(graph.objects(node, predicate), None)
        if value is not None:
            return str(value)
    return None


def identity_key(graph, node):
    """A stable key for pairing the "same" blank-node structure (e.g. a creator) across
    source and target -- prefers an identifier (ORCID/ROR/etc.) since that's least likely
    to coincidentally collide or to have been edited itself."""
    if not isinstance(node, BNode):
        return None
    return _first_value(graph, node, MATCH_KEY_PREDICATES)


def identity_label(graph, node):
    """A short human label for a blank node (e.g. a creator/publisher/contact), used to
    tag which one a change belongs to -- prefers a name over an identifier for
    readability."""
    if not isinstance(node, BNode):
        return None
    return _first_value(graph, node, LABEL_KEY_PREDICATES)


def pair_bnode_values(source_graph, source_values, target_graph, target_values):
    """Pairs blank-node values of one predicate (e.g. several dct:creator entries)
    between source and target using an identity key (identifier/name/title) found on
    each node. Falls back to positional pairing only when exactly one is left on each
    side with no key to go on. Returns (pairs, unmatched_source, unmatched_target)."""
    source_keyed = [(v, identity_key(source_graph, v)) for v in source_values]
    target_keyed = [(v, identity_key(target_graph, v)) for v in target_values]

    pairs = []
    used_target_ids = set()
    remaining_source = []
    for node, key in source_keyed:
        match = None
        if key is not None:
            for t_node, t_key in target_keyed:
                if t_key == key and id(t_node) not in used_target_ids:
                    match = t_node
                    break
        if match is not None:
            pairs.append((node, match))
            used_target_ids.add(id(match))
        else:
            remaining_source.append((node, key))

    remaining_target = [(t, k) for t, k in target_keyed if id(t) not in used_target_ids]

    if len(remaining_source) == 1 and len(remaining_target) == 1:
        pairs.append((remaining_source[0][0], remaining_target[0][0]))
        remaining_source, remaining_target = [], []

    unmatched_source = [n for n, _ in remaining_source]
    unmatched_target = [n for n, _ in remaining_target]
    return pairs, unmatched_source, unmatched_target


# --- recursive, leaf-level diff ---------------------------------------------

def diff_node_properties(source_graph, source_node, target_graph, target_node, path, rows, max_depth=4, _depth=0):
    """Recursively compares every property of source_node vs target_node (the record's
    own URI at the top, or a nested blank node lower down), appending one row per actual
    difference to `rows`. `path` is the breadcrumb of predicate/label segments leading
    here. Each row carries `target_subject` -- the real node in target_graph the change
    should be applied to -- so a leaf-level change deep inside a matched structure (e.g.
    one creator's email) can be applied without touching anything else on that structure.
    """
    if _depth >= max_depth:
        return
    all_predicates = (
        set(source_graph.predicates(source_node)) | set(target_graph.predicates(target_node))
    ) - IGNORED_PROPERTIES

    for predicate in sorted(all_predicates, key=str):
        source_values = list(source_graph.objects(source_node, predicate))
        target_values = list(target_graph.objects(target_node, predicate))

        source_plain = [v for v in source_values if not isinstance(v, BNode)]
        target_plain = [v for v in target_values if not isinstance(v, BNode)]
        source_bnodes = [v for v in source_values if isinstance(v, BNode)]
        target_bnodes = [v for v in target_values if isinstance(v, BNode)]

        # -- plain (literal/URIRef) values: multiset add/remove --
        if source_plain or target_plain:
            source_counts = Counter(canon_value(source_graph, v) for v in source_plain)
            target_counts = Counter(canon_value(target_graph, v) for v in target_plain)
            if source_counts != target_counts:
                remaining_target = Counter(target_counts)
                added = []
                for v in source_plain:
                    key = canon_value(source_graph, v)
                    if remaining_target.get(key, 0) > 0:
                        remaining_target[key] -= 1
                    else:
                        added.append(v)
                remaining_source = Counter(source_counts)
                removed = []
                for v in target_plain:
                    key = canon_value(target_graph, v)
                    if remaining_source.get(key, 0) > 0:
                        remaining_source[key] -= 1
                    else:
                        removed.append(v)
                if added or removed:
                    rows.append({
                        "path": path + [qname(predicate)],
                        "predicate": predicate,
                        "target_subject": target_node,
                        "current": target_plain,
                        "new": source_plain,
                        "added": added,
                        "removed": removed,
                        "source_graph": source_graph,
                        "target_graph": target_graph,
                    })

        # -- blank-node valued: pair up: recurse into matches, report whole structures
        #    for genuinely added/removed ones --
        if source_bnodes or target_bnodes:
            pairs, unmatched_source, unmatched_target = pair_bnode_values(
                source_graph, source_bnodes, target_graph, target_bnodes
            )
            for s_node, t_node in pairs:
                label = identity_label(target_graph, t_node) or identity_label(source_graph, s_node)
                segment = qname(predicate) + (f" ({label})" if label else "")
                diff_node_properties(source_graph, s_node, target_graph, t_node, path + [segment], rows, max_depth, _depth + 1)
            for s_node in unmatched_source:
                label = identity_label(source_graph, s_node)
                segment = qname(predicate) + (f" (new: {label})" if label else "")
                rows.append({
                    "path": path + [segment], "predicate": predicate, "target_subject": target_node,
                    "current": [], "new": [s_node], "added": [s_node], "removed": [],
                    "source_graph": source_graph, "target_graph": target_graph,
                })
            for t_node in unmatched_target:
                label = identity_label(target_graph, t_node)
                segment = qname(predicate) + (f" (removed: {label})" if label else "")
                rows.append({
                    "path": path + [segment], "predicate": predicate, "target_subject": target_node,
                    "current": [t_node], "new": [], "added": [], "removed": [t_node],
                    "source_graph": source_graph, "target_graph": target_graph,
                })


def diff_record(source_graph, source_uri, target_graph, target_uri):
    rows = []
    diff_node_properties(source_graph, source_uri, target_graph, target_uri, [], rows)
    return rows


def describe_value(graph, node, _depth=0, _max_depth=3):
    if isinstance(node, Literal):
        if node.language:
            text = f'"{node}"@{node.language}'
        elif node.datatype and node.datatype != XSD.string:
            text = f'"{node}"^^{qname(node.datatype)}'
        else:
            text = f'"{node}"'
    elif isinstance(node, BNode):
        if _depth >= _max_depth:
            text = "{...}"
        else:
            parts = [f"{qname(p)}={describe_value(graph, o, _depth + 1, _max_depth)}" for p, o in graph.predicate_objects(node)]
            text = "{" + ", ".join(parts) + "}" if parts else "{}"
    else:
        text = f"<{node}>"
    return text


def apply_row(working_graph, source_graph, row):
    """Mutates working_graph (a copy of the target record's current graph) to reflect one
    diff row: removes each of row['removed'] and adds each of row['added'] on
    row['target_subject'], copying in any nested blank-node structure from source_graph
    for an added value."""
    subject = row["target_subject"]
    predicate = row["predicate"]
    for value in row["removed"]:
        if isinstance(value, BNode):
            for triple in concise_bounded_description(working_graph, value):
                working_graph.remove(triple)
        working_graph.remove((subject, predicate, value))
    for value in row["added"]:
        working_graph.add((subject, predicate, value))
        if isinstance(value, BNode):
            for triple in concise_bounded_description(source_graph, value):
                working_graph.add(triple)


# --- matching datasets/distributions between the two catalogues by title --------------

def index_members_by_title(container_graph, container_uri, token, kind_label="record"):
    """Fetch every member of container_uri (catalogue -> datasets, or dataset ->
    distributions) and index each by its own dct:title value(s). Returns (members,
    title_index, warning) where members is a list of (uri, graph), title_index maps
    title string -> list of member uris sharing it, and warning is a diagnostic string
    (or None) for when nothing was found."""
    member_uris = list_member_uris(container_graph, container_uri)
    warning = None
    if not member_uris:
        predicates_present = sorted(set(str(p) for p in container_graph.predicates(container_uri)))
        if predicates_present:
            warning = (
                f"No {kind_label}s found under {container_uri} via ldp:contains, dcat:dataset, "
                f"or dcat:distribution. Predicates this record does have: "
                + ", ".join(qname(URIRef(p)) for p in predicates_present)
            )
        else:
            warning = f"No triples at all were found for {container_uri} -- check the URL matches exactly."
    members = []
    title_index = defaultdict(list)
    for member_uri in member_uris:
        member_graph, member_uri = fetch_graph(str(member_uri), token=token)
        members.append((member_uri, member_graph))
        for title in member_graph.objects(member_uri, DCTERMS.title):
            title_index[str(title)].append(member_uri)
    return members, title_index, warning


def match_by_title(source_members, target_members, target_title_index):
    """For each source member, find the single target member sharing at least one title.
    Returns (matches, unmatched, ambiguous):
      matches   -- list of (source_uri, source_graph, target_uri, target_graph)
      unmatched -- list of (source_uri, source_graph) with no title match on the target
      ambiguous -- list of (source_uri, source_graph, {candidate target uris})"""
    target_graph_by_uri = dict(target_members)
    matches, unmatched, ambiguous = [], [], []
    for source_uri, source_graph in source_members:
        candidates = set()
        for title in source_graph.objects(source_uri, DCTERMS.title):
            candidates.update(target_title_index.get(str(title), []))
        if not candidates:
            unmatched.append((source_uri, source_graph))
        elif len(candidates) > 1:
            ambiguous.append((source_uri, source_graph, candidates))
        else:
            target_uri = next(iter(candidates))
            matches.append((source_uri, source_graph, target_uri, target_graph_by_uri[target_uri]))
    return matches, unmatched, ambiguous


def unmatched_targets(target_members, matches):
    """match_by_title only reports source-side members with no match (`unmatched`) -- it
    never surfaces a target member that no source member matched (there's no "loop over
    the target side" in that function). This is the mirror image: given the full list of
    target members and the `matches` that match_by_title found, returns the target members
    that were never claimed by any match -- i.e. exist only on the target side."""
    matched_target_uris = {target_uri for _, _, target_uri, _ in matches}
    return [(uri, graph) for uri, graph in target_members if uri not in matched_target_uris]


def display_title(graph, uri):
    title = next(graph.objects(uri, DCTERMS.title), None)
    return str(title) if title else str(uri)


# --- creating a brand-new record (dataset/distribution) under a parent on the other FDP ---
# Mirrors transfer_fdp_dataset_simple.ipynb's create flow exactly, generalised to work in
# either direction (source-only record -> create in target, or target-only -> create in
# source) and for either record kind ("dataset" or "distribution").

def prepare_record_for_parent(source_graph, source_uri, parent_uri):
    """A concise bounded description of source_uri, with server-managed properties
    stripped and its own dct:isPartOf reset to point at parent_uri -- the catalogue (for a
    dataset) or dataset (for a distribution) this new copy should be created under."""
    record = concise_bounded_description(source_graph, source_uri)
    for prop in SERVER_MANAGED_PROPERTIES:
        record.remove((source_uri, prop, None))
    record.remove((source_uri, DCTERMS.isPartOf, None))
    record.add((source_uri, DCTERMS.isPartOf, parent_uri))
    return record


def create_record(base_url, token, record_graph, record_type):
    """POSTs record_graph to {base_url}/{record_type} ('dataset' or 'distribution') to
    create a brand-new record. Returns (new_uri, created_graph) -- new_uri comes from the
    Location response header, same as the FDP REST API's normal create response."""
    turtle_body = record_graph.serialize(format="turtle")
    response = requests.post(
        f"{base_url}/{record_type}",
        data=turtle_body.encode("utf-8"),
        headers={
            "Content-Type": "text/turtle",
            "Accept": "text/turtle",
            "Authorization": f"Bearer {token}",
        },
    )
    response.encoding = "utf-8"
    raise_for_status(response)
    created = Graph()
    created.parse(data=response.text, format="turtle")
    new_uri = URIRef(response.headers["Location"])
    return new_uri, created


def update_record_identifier(record_uri, token, record_graph):
    """Overwrites dct:identifier on record_graph with the record's own new URI (used right
    after create_record, unless the caller chose to carry over the source's identifier)."""
    updated = Graph()
    for triple in record_graph:
        updated.add(triple)
    updated.remove((record_uri, DCTERMS.identifier, None))
    updated.add((record_uri, DCTERMS.identifier, Literal(str(record_uri))))
    turtle_body = updated.serialize(format="turtle")
    response = requests.put(
        str(record_uri),
        data=turtle_body.encode("utf-8"),
        headers={
            "Content-Type": "text/turtle",
            "Accept": "text/turtle",
            "Authorization": f"Bearer {token}",
        },
    )
    response.encoding = "utf-8"
    raise_for_status(response)
    result = Graph()
    result.parse(data=response.text, format="turtle")
    return result


def set_record_state(record_uri, token, state):
    """PUTs {record_uri}/meta/state -- state is e.g. 'PUBLISHED' or 'DRAFT'."""
    response = requests.put(
        f"{record_uri}/meta/state",
        json={"current": state},
        headers={"Authorization": f"Bearer {token}"},
    )
    response.encoding = "utf-8"
    raise_for_status(response)
    return response.json()
