# Scholarly Source Adapter — Draft 1 Mapping Specification

**Date:** 2026-12-07  
**Status:** Design specification; implementation not yet started  
**Applies to:** Knowledge Graph 2.0 Draft 1  
**Purpose:** Define a small, provider-independent research result and conservative mapping into the existing graph schema before writing API clients.

## 1. Provider responsibilities

### Crossref

Use the public REST API for broad scholarly publication metadata and DOI resolution.

- Search endpoint: `GET https://api.crossref.org/works`
- DOI lookup: `GET https://api.crossref.org/works/{url-encoded-doi}`
- Read the work object from `message` for a DOI lookup, or `message.items[]` for search.
- Useful fields include `DOI`, `title[]`, `author[]`, `publisher`, `type`, `URL`, `issued.date-parts`, `published-online.date-parts`, `published-print.date-parts`, `container-title[]`, `volume`, `issue`, `page`, `license[]`, `update-to[]`, and optional `abstract`.
- Crossref metadata is deposited by members and trusted sources. It is bibliographic metadata, not proof that a scientific claim is true. Some deposited abstracts may be copyrighted.

### Europe PMC

Use the public Articles REST API for biomedical/life-science discovery, richer article records, abstracts, and eligible full-text availability.

- Search endpoint: `GET https://www.ebi.ac.uk/europepmc/webservices/rest/search`
- Request `format=json`; use `resultType=lite` for bounded candidate discovery and `resultType=core` only for a small selected set requiring richer metadata.
- Useful fields include `id`, `source`, `pmid`, `pmcid`, `doi`, `title`, `authorString`, `journalTitle`, `pubYear`, `firstPublicationDate`, `isOpenAccess`, `isPreprint`, `abstractText`, and (in core results) full-text link and other article metadata fields when present.
- A PMCID or an open-access flag alone is not a licence grant for arbitrary reuse. Before extracting or retaining full-text passages, inspect the actual article licence and comply with its terms. The first adapter version should use abstracts and metadata only; full-text retrieval is a later, separately tested capability.

## 2. Normalized publication result

The provider adapters must return the same compact internal shape. Missing data is represented as `None` (or an empty list for authors); do not invent values.

```python
{
    "provider": "crossref" | "europe_pmc",
    "provider_record_id": str | None,
    "identifiers": {
        "doi": str | None,
        "pmid": str | None,
        "pmcid": str | None
    },
    "title": str | None,
    "authors": list[str],
    "year": int | None,
    "publisher": str | None,
    "canonical_url": str | None,
    "publication_type": str | None,
    "journal_title": str | None,
    "volume": str | None,
    "issue": str | None,
    "pages": str | None,
    "first_publication_date": str | None,
    "abstract": str | None,
    "is_preprint": bool | None,
    "is_open_access": bool | None,
    "licences": list[{"url": str | None, "start_date": str | None}],
    "updates": list[dict],
    "retrieved_at": str
}
```

This is a research-result object, **not** a Knowledge Graph record. Keep it compact: normalize whitespace, cap abstract length, preserve the original provider and identifiers, and do not copy entire full-text articles into prompts or graph records.

## 3. Deterministic normalization rules

### Crossref

- DOI: read `DOI`, trim whitespace, normalize case for matching, but retain a display form.
- Title: first non-empty value from `title[]`; do not concatenate unrelated translated titles.
- Authors: map each author to a readable name using `name` when supplied, otherwise `given + family`; omit empty entries.
- Year/date: use the first valid date in this order: `issued.date-parts`, `published-online.date-parts`, `published-print.date-parts`. Accept a year-only date; do not manufacture month/day.
- Publisher: use `publisher` only when non-empty.
- Canonical URL: use the deposited `URL`; if absent but DOI exists, use the standard DOI resolver URL.
- Journal/container fields: use the first non-empty `container-title[]`; keep volume, issue, and page as provider metadata, not as extra Draft 1 source fields.
- Preprint: do not infer from title text. Set only when the provider record type has been explicitly mapped by a reviewed allowlist; otherwise leave unknown.
- Abstract: optional and may contain JATS/XML markup. Normalize to readable text only with a tested parser; if parsing is uncertain, omit it rather than passing markup to the LLM.
- Licences and `update-to`: retain in the research result for quality checks; do not imply peer review or absence of retraction when fields are missing.

### Europe PMC

- Provider record ID: combine `source` and `id` for internal traceability; preserve PMID, PMCID, and DOI separately when present.
- Title: use the non-empty `title`.
- Authors: prefer `authorString` as a faithful display string; do not split it heuristically into individual authors in the first version.
- Year/date: use valid `pubYear`; otherwise use the year component of `firstPublicationDate`.
- Publisher: usually unavailable in the lite/core result; leave `None` unless a verified field is supplied.
- Canonical URL: prefer a provider-supplied article URL if present; otherwise construct a stable DOI resolver URL only from a valid DOI. Keep Europe PMC record identity separately.
- Journal, volume, issue, pages: retain as research metadata where available.
- Preprint/open access: parse provider booleans/flags conservatively; unknown or malformed values remain unknown.
- Abstract: use `abstractText` only when present. It is source material for analysis, not automatically a reusable quotation.

## 4. Deduplication and identity

1. Normalize DOI by removing a leading `https://doi.org/` or `http://dx.doi.org/`, trimming whitespace, and case-folding for comparisons.
2. Merge Crossref and Europe PMC search results only when a normalized DOI matches. If DOI is absent, use the provider plus its own stable record identifier; do not merge by title similarity alone.
3. If a graph source already has the same DOI, reuse that source ID after checking that the existing record is compatible. If not, return a possible-duplicate warning; do not silently overwrite or merge records.
4. Draft 1 source records do not have fields for PMID, PMCID, journal issue, licence, or provider record IDs. Do not add unknown fields, because `additionalProperties: false` rejects them. Retain these values in the transient research report until an explicit schema evolution is approved.
5. Generated graph IDs must satisfy the Draft 1 identifier pattern and be globally unique across all record collections. Use deterministic, collision-resistant IDs based on a stable digest of provider identity/DOI, then check for collisions against the current graph before staging.

## 5. Mapping to Draft 1 graph records

### Source

Required: `id`, `type`, `title`.

- `type`: `publication` (must exist in `vocabularies.source_types`).
- `title`: verified publication title.
- `authors`: normalized display strings when available.
- `year`: verified integer year when available.
- `publisher`: only when available.
- `url`: verified canonical URL.
- `doi`: normalized DOI when available.
- `citation`: concise citation string only when enough fields are present to build it without guessing.
- `notes`: avoid using as a substitute for missing structured fields. If used, clearly label provider and retrieval provenance.

Do not add journal, PMID, PMCID, abstract, licence, retraction, or provider-specific fields to Draft 1 source objects.

### Evidence item

Only create an evidence item when retrieved text has actually been inspected and is relevant to a specific proposed statement.

- `source_id`: the source record ID.
- `kind`: `passage` (must exist in `vocabularies.evidence_kinds`).
- `locator`: `Abstract` for an abstract-level source, or a precise verified section/paragraph locator for eligible full text.
- `description`: a concise, faithful summary in the graph's default language; do not claim support stronger than the passage warrants.
- `method`: e.g. `abstract_review` or `licensed_full_text_review`.
- `context`: may record provider and retrieval date if useful and schema-valid.
- `provenance`: use an allowed origin such as `imported` or `ai_generated` only in accordance with the actual operation; do not imply a human reviewed the evidence if they did not.

The first implementation should not store full abstracts or article text as evidence descriptions. The bounded research report can retain a short excerpt/summary and the exact locator for review, subject to source terms.

### Evidence link

- Link only to an existing or proposed statement ID.
- `stance` must be one of `supports`, `contradicts`, `contextual`, or `undercuts`.
- A bibliographic record alone cannot justify an evidence link. The agent must inspect the actual abstract/passage and explain why it bears on the statement.
- Preserve conflicting evidence; do not auto-adjudicate consensus.

### Statement

Statements remain subject–predicate–object records governed by the existing predicate vocabulary and Draft 1 constraints. External publication discovery must not fabricate statements. Any new statement must be separately formulated, linked to its evidence, validated, and staged for human review.

## 6. Research and proposal boundary

The current notebook's Agent 1 exposes one model tool, `build_context`, which executes the restricted BASIC graph-read interpreter. The external scholarly adapter must initially remain a separate Python read-only component. Do not add unrestricted HTTP, shell, or arbitrary Python execution to the BASIC interpreter.

Preferred integration sequence:

1. Python performs bounded provider searches using explicit query, result limit, timeout, and retrieval timestamp.
2. Deterministic normalization and DOI deduplication produce a compact candidate list.
3. A human or the research agent selects a small number of candidates.
4. Fetch core metadata/abstracts only for selected records.
5. The LLM receives graph context plus the compact selected publication/abstract data, with provider IDs and retrieval metadata intact.
6. The LLM returns a research report and proposed statement/evidence mappings; deterministic Python constructs Draft 1 records and validates the complete proposal.
7. Stage against graph ID/revision. Human approval remains mandatory.

This separates unreliable model-generated search commands from deterministic external retrieval and avoids changing BASIC interpreter semantics. A later tool-call integration can be considered only after the Python adapter and mock tests are stable.

## 7. First implementation acceptance tests

Use saved, minimal mock payloads; unit tests must not require network access.

- Crossref: missing optional fields; multiple titles; author with name vs given/family; year-only and full date-parts; malformed dates; missing DOI; XML abstract; update-to/retraction metadata; URL absent.
- Europe PMC: missing identifiers; authorString absent; year-only publication date; abstract absent; preprint/open-access flags unknown; core vs lite records.
- Normalization: DOI URL prefix removal, case-insensitive DOI matching, stable IDs, dedup across providers, no title-only merging.
- Mapping: no unsupported source fields; valid source type/evidence kind/stance; no evidence link without a statement; no evidence item without a source; no fabricated locator; duplicate IDs rejected.
- Safety: request limits enforced; response-size and abstract-length caps enforced; HTTP 429/5xx retry with bounded exponential backoff; 4xx non-transient errors surfaced; no writes to the active graph.
- Integration: run against an isolated graph copy and confirm the active production graph ID, revision, and content are unchanged.

## 8. Official API documentation

- Europe PMC Articles REST API: https://dev.europepmc.org/RestfulWebService
- Crossref REST API: https://www.crossref.org/documentation/retrieve-metadata/rest-api
- Crossref metadata JSON format: https://github.com/CrossRef/rest-api-doc/blob/master/api_format.md

