"""Bounded, read-only scholarly metadata adapter for Knowledge Graph 2.0 Draft 1.

Version 1 deliberately retrieves metadata and abstracts only. It never writes to
the active graph and never treats bibliographic metadata as claim evidence.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


CROSSREF_API = "https://api.crossref.org/works"
EUROPE_PMC_API = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
DEFAULT_TIMEOUT = 15
MAX_RESPONSE_BYTES = 2_000_000
MAX_ABSTRACT_CHARS = 12_000
MAX_RESULTS = 10
USER_AGENT = "KnowledgeGraph2-ScholarlyAdapter/1.0 (read-only)"


class _TextExtractor(HTMLParser):
    # Only block-level tags separate words. Inline tags such as <sub> or <i>
    # must not split terms like H2O or Ca2+.
    BLOCK_TAGS = {"p", "br", "div", "li", "sec", "title", "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def _separate(self, tag: str) -> None:
        if tag.split(":")[-1] in self.BLOCK_TAGS:
            self.parts.append(" ")

    def handle_starttag(self, tag: str, attrs: list) -> None:
        self._separate(tag)

    def handle_endtag(self, tag: str) -> None:
        self._separate(tag)

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _clean_text(value: Any, limit: int | None = None) -> str | None:
    if not isinstance(value, str):
        return None
    text = re.sub(r"\s+", " ", value).strip()
    if not text:
        return None
    return text[:limit] if limit else text


def _clean_abstract(value: Any) -> str | None:
    raw = _clean_text(value)
    if not raw:
        return None
    parser = _TextExtractor()
    try:
        parser.feed(raw)
        parser.close()
        text = "".join(parser.parts)
    except Exception:
        return None
    text = html.unescape(re.sub(r"\s+", " ", text)).strip()
    return text[:MAX_ABSTRACT_CHARS] or None


def normalize_doi(value: Any) -> str | None:
    text = _clean_text(value)
    if not text:
        return None
    text = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", text, flags=re.I)
    text = text.strip().casefold()
    return text or None


def _first_text(values: Any) -> str | None:
    if isinstance(values, list):
        for value in values:
            text = _clean_text(value)
            if text:
                return text
    return _clean_text(values)


def _valid_year(value: Any) -> int | None:
    try:
        year = int(value)
    except (TypeError, ValueError):
        return None
    return year if 1 <= year <= 9999 else None


def _crossref_year(record: dict) -> int | None:
    for key in ("issued", "published-online", "published-print"):
        date = record.get(key, {})
        parts = date.get("date-parts") if isinstance(date, dict) else None
        if isinstance(parts, list) and parts and isinstance(parts[0], list) and parts[0]:
            year = _valid_year(parts[0][0])
            if year:
                return year
    return None


def _crossref_authors(values: Any) -> list[str]:
    result = []
    if not isinstance(values, list):
        return result
    for author in values:
        if not isinstance(author, dict):
            continue
        name = _clean_text(author.get("name"))
        if not name:
            name = " ".join(filter(None, (
                _clean_text(author.get("given")),
                _clean_text(author.get("family")),
            )))
        if name:
            result.append(name)
    return result


def normalize_crossref(record: dict, retrieved_at: str | None = None) -> dict:
    if not isinstance(record, dict):
        raise TypeError("Crossref record must be an object.")
    doi_display = _clean_text(record.get("DOI"))
    doi = normalize_doi(doi_display)
    title = _first_text(record.get("title"))
    url = _clean_text(record.get("URL"))
    if not url and doi:
        url = "https://doi.org/" + doi
    license_values = record.get("license") if isinstance(record.get("license"), list) else []
    licences = []
    for item in license_values:
        if isinstance(item, dict):
            licences.append({
                "url": _clean_text(item.get("URL")),
                "start_date": _clean_text(item.get("start", {}).get("date-time"))
                    if isinstance(item.get("start"), dict) else None,
            })
    return {
        "provider": "crossref",
        "provider_record_id": doi or None,
        "identifiers": {"doi": doi, "pmid": None, "pmcid": None},
        "title": title,
        "authors": _crossref_authors(record.get("author")),
        "year": _crossref_year(record),
        "publisher": _clean_text(record.get("publisher")),
        "canonical_url": url,
        "publication_type": _clean_text(record.get("type")),
        "journal_title": _first_text(record.get("container-title")),
        "volume": _clean_text(record.get("volume")),
        "issue": _clean_text(record.get("issue")),
        "pages": _clean_text(record.get("page")),
        "first_publication_date": None,
        "abstract": _clean_abstract(record.get("abstract")),
        "is_preprint": None,
        "is_open_access": None,
        "licences": licences,
        "updates": record.get("update-to", []) if isinstance(record.get("update-to"), list) else [],
        "retrieved_at": retrieved_at or datetime.now(timezone.utc).isoformat(),
    }


def _provider_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().casefold()
        if normalized in ("y", "yes", "true", "1"):
            return True
        if normalized in ("n", "no", "false", "0"):
            return False
    return None


def normalize_europe_pmc(record: dict, retrieved_at: str | None = None) -> dict:
    if not isinstance(record, dict):
        raise TypeError("Europe PMC record must be an object.")
    source = _clean_text(record.get("source"))
    record_id = _clean_text(record.get("id"))
    pmid = _clean_text(record.get("pmid"))
    pmcid = _clean_text(record.get("pmcid"))
    doi = normalize_doi(record.get("doi"))
    provider_id = ":".join(x for x in (source, record_id) if x) or None
    year = _valid_year(record.get("pubYear"))
    first_date = _clean_text(record.get("firstPublicationDate"))
    if year is None and first_date:
        match = re.match(r"^(\d{4})", first_date)
        year = _valid_year(match.group(1)) if match else None
    url = _clean_text(record.get("url"))
    if not url and doi:
        url = "https://doi.org/" + doi
    authors = []
    author_string = _clean_text(record.get("authorString"))
    if author_string:
        authors = [author_string]
    # "core" results nest journal and publication type; "lite" results are flat.
    journal_info = record.get("journalInfo")
    journal_info = journal_info if isinstance(journal_info, dict) else {}
    journal = journal_info.get("journal")
    journal = journal if isinstance(journal, dict) else {}
    publication_type = _clean_text(record.get("pubType"))
    type_list = record.get("pubTypeList")
    if not publication_type and isinstance(type_list, dict):
        values = type_list.get("pubType")
        if isinstance(values, list):
            publication_type = "; ".join(filter(None, map(_clean_text, values))) or None
    is_preprint = _provider_bool(record.get("isPreprint"))
    if is_preprint is None and source == "PPR":
        is_preprint = True
    return {
        "provider": "europe_pmc",
        "provider_record_id": provider_id,
        "identifiers": {"doi": doi, "pmid": pmid, "pmcid": pmcid},
        "title": _clean_text(record.get("title")),
        "authors": authors,
        "year": year,
        "publisher": _clean_text(record.get("publisher")),
        "canonical_url": url,
        "publication_type": publication_type,
        "journal_title": _clean_text(record.get("journalTitle")) or _clean_text(journal.get("title")),
        "volume": _clean_text(record.get("journalVolume")) or _clean_text(journal_info.get("volume")),
        "issue": _clean_text(record.get("issue")) or _clean_text(journal_info.get("issue")),
        "pages": _clean_text(record.get("pageInfo")),
        "first_publication_date": first_date,
        "abstract": _clean_abstract(record.get("abstractText")),
        "is_preprint": is_preprint,
        "is_open_access": _provider_bool(record.get("isOpenAccess")),
        "licences": [],
        "updates": [],
        "retrieved_at": retrieved_at or datetime.now(timezone.utc).isoformat(),
    }


def _request_json(url: str, timeout: int = DEFAULT_TIMEOUT,
                  max_bytes: int = MAX_RESPONSE_BYTES, retries: int = 2) -> dict:
    if not 1 <= timeout <= 60:
        raise ValueError("timeout must be between 1 and 60 seconds.")
    if not 1 <= max_bytes <= MAX_RESPONSE_BYTES:
        raise ValueError("max_bytes exceeds the adapter safety limit.")
    if not 0 <= retries <= 3:
        raise ValueError("retries must be between 0 and 3.")
    request = Request(url, headers={
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    })
    for attempt in range(retries + 1):
        try:
            with urlopen(request, timeout=timeout) as response:
                raw = response.read(max_bytes + 1)
            if len(raw) > max_bytes:
                raise ValueError("Provider response exceeds the configured size limit.")
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError("Provider response must be a JSON object.")
            return data
        except HTTPError as exc:
            if exc.code == 429 or 500 <= exc.code <= 599:
                if attempt < retries:
                    time.sleep(min(0.5 * (2 ** attempt), 2.0))
                    continue
            raise
        except (URLError, TimeoutError):
            if attempt < retries:
                time.sleep(min(0.5 * (2 ** attempt), 2.0))
                continue
            raise
    raise RuntimeError("Provider request failed after bounded retries.")


def search_crossref(query: str, limit: int = 5, timeout: int = DEFAULT_TIMEOUT) -> list[dict]:
    query = _clean_text(query, 500)
    if not query:
        raise ValueError("query must not be empty.")
    limit = max(1, min(int(limit), MAX_RESULTS))
    url = CROSSREF_API + "?" + urlencode({"query": query, "rows": limit})
    data = _request_json(url, timeout=timeout)
    message = data.get("message", {})
    items = message.get("items", []) if isinstance(message, dict) else []
    return [normalize_crossref(x) for x in items[:limit] if isinstance(x, dict)]


def search_europe_pmc(query: str, limit: int = 5, timeout: int = DEFAULT_TIMEOUT) -> list[dict]:
    query = _clean_text(query, 500)
    if not query:
        raise ValueError("query must not be empty.")
    limit = max(1, min(int(limit), MAX_RESULTS))
    params = {"query": query, "format": "json", "resultType": "lite", "pageSize": limit}
    data = _request_json(EUROPE_PMC_API + "?" + urlencode(params), timeout=timeout)
    results = data.get("resultList", {}).get("result", [])
    return [normalize_europe_pmc(x) for x in results[:limit] if isinstance(x, dict)]


def fetch_europe_pmc_core(record: dict, timeout: int = DEFAULT_TIMEOUT) -> dict | None:
    """Fetch the abstract and full metadata for one selected publication.

    Search results are "lite" and carry no abstract. Returns None when Europe
    PMC has no record whose identity matches the requested one.
    """
    ids = record.get("identifiers") or {}
    pmid = _clean_text(ids.get("pmid"))
    doi = normalize_doi(ids.get("doi"))
    provider_id = None
    if record.get("provider") == "europe_pmc":
        provider_id = _clean_text(record.get("provider_record_id"))
    safe = r"[A-Za-z0-9._-]+"
    if pmid and re.fullmatch(r"\d+", pmid):
        query = f"EXT_ID:{pmid} AND SRC:MED"
    elif provider_id and re.fullmatch(f"{safe}:{safe}", provider_id):
        source, record_id = provider_id.split(":")
        query = f"EXT_ID:{record_id} AND SRC:{source}"
    elif doi and '"' not in doi:
        pmid = None
        query = f'DOI:"{doi}"'
    else:
        raise ValueError("A PMID, Europe PMC record ID, or DOI is required.")
    params = {"query": query, "format": "json", "resultType": "core", "pageSize": 1}
    data = _request_json(EUROPE_PMC_API + "?" + urlencode(params), timeout=timeout)
    results = data.get("resultList", {}).get("result", [])
    if not results or not isinstance(results[0], dict):
        return None
    found = normalize_europe_pmc(results[0])
    found_doi = found["identifiers"]["doi"]
    if doi and found_doi and found_doi != doi:
        return None
    if query.startswith("DOI:") and found_doi != doi:
        return None
    if query.endswith("SRC:MED") and pmid and found["identifiers"]["pmid"] != pmid:
        return None
    return found


def deduplicate_publications(records: list[dict]) -> list[dict]:
    """Merge only exact normalized DOI matches; never title-match."""
    result: list[dict] = []
    doi_index: dict[str, int] = {}
    identity_index: dict[tuple[str, str], int] = {}
    for record in records:
        ids = record.get("identifiers", {}) if isinstance(record, dict) else {}
        doi = normalize_doi(ids.get("doi")) if isinstance(ids, dict) else None
        provider = record.get("provider")
        provider_id = record.get("provider_record_id")
        index = doi_index.get(doi) if doi else None
        if index is None and not doi and provider and provider_id:
            index = identity_index.get((provider, provider_id))
        if index is None:
            result.append(record.copy())
            index = len(result) - 1
        else:
            current = result[index]
            # Preserve first-seen values; fill only missing values from exact DOI match.
            for key, value in record.items():
                if key == "identifiers" and isinstance(value, dict):
                    merged = dict(current.get(key) or {})
                    for name, identifier in value.items():
                        if not merged.get(name):
                            merged[name] = identifier
                    current[key] = merged
                elif (current.get(key) in (None, "", []) and value not in (None, "", [])):
                    current[key] = value
            current["providers"] = sorted(set(current.get("providers", [current.get("provider")]) + [provider]))
        if doi:
            doi_index[doi] = index
        if provider and provider_id:
            identity_index[(provider, provider_id)] = index
    return result


def _stable_source_id(record: dict) -> str:
    identifiers = record.get("identifiers", {})
    doi = normalize_doi(identifiers.get("doi")) if isinstance(identifiers, dict) else None
    identity = "doi:" + doi if doi else str(record.get("provider")) + ":" + str(record.get("provider_record_id"))
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
    return "src.pub." + digest


def map_publication_to_source(record: dict, graph: dict) -> dict:
    """Map only fields supported by Draft 1; reject collisions/unknowns."""
    title = _clean_text(record.get("title"))
    if not title:
        raise ValueError("A verified publication title is required.")
    wanted_doi = normalize_doi((record.get("identifiers") or {}).get("doi"))
    if wanted_doi:
        for item in graph.get("sources", []):
            if isinstance(item, dict) and normalize_doi(item.get("doi")) == wanted_doi:
                warnings = ["A source with this DOI already exists and is reused."]
                if (_clean_text(item.get("title")) or "").casefold() != title.casefold():
                    warnings.append("Possible duplicate: titles differ; review before reuse.")
                return {"source": item.copy(), "existing": True, "warnings": warnings}
    source_id = _stable_source_id(record)
    all_ids = {
        item.get("id")
        for collection in graph.values() if isinstance(collection, list)
        for item in collection if isinstance(item, dict)
    }
    if source_id in all_ids:
        existing = next(
            (item for item in graph.get("sources", [])
             if isinstance(item, dict) and item.get("id") == source_id),
            None,
        )
        if existing is None:
            raise ValueError(
                "Generated publication source ID collides with a different graph record."
            )
        if existing.get("doi") and normalize_doi(existing.get("doi")) != normalize_doi(
            (record.get("identifiers") or {}).get("doi")
        ):
            raise ValueError("Existing source ID has an incompatible DOI.")
        return {"source": existing.copy(), "existing": True, "warnings": ["Matching source ID already exists; review compatibility before reuse."]}
    source = {"id": source_id, "type": "publication", "title": title}
    authors = record.get("authors")
    if isinstance(authors, list):
        clean_authors = [x for x in (_clean_text(a) for a in authors) if x]
        if clean_authors:
            source["authors"] = clean_authors
    year = _valid_year(record.get("year"))
    if year:
        source["year"] = year
    for field in ("publisher", "canonical_url"):
        value = _clean_text(record.get(field))
        if value:
            source["publisher" if field == "publisher" else "url"] = value
    doi = normalize_doi((record.get("identifiers") or {}).get("doi"))
    if doi:
        source["doi"] = doi
    citation_parts = []
    if source.get("authors"):
        citation_parts.append(", ".join(source["authors"]))
    if year:
        citation_parts.append(f"({year})")
    citation_parts.append(title)
    if source.get("publisher"):
        citation_parts.append(source["publisher"])
    if len(citation_parts) >= 2:
        source["citation"] = ". ".join(citation_parts)
    return {"source": source, "existing": False, "warnings": []}


def build_abstract_evidence_item(source_id: str, evidence_id: str,
                                 description: str, retrieved_at: str,
                                 statement_id: str | None = None) -> dict:
    """Create an abstract-level evidence item only when explicitly reviewed.

    A separate evidence_link is required to connect it to a statement.
    """
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", source_id or ""):
        raise ValueError("Invalid source_id.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", evidence_id or ""):
        raise ValueError("Invalid evidence_id.")
    description = _clean_text(description, 2000)
    if not description:
        raise ValueError("A reviewed evidence description is required.")
    item = {
        "id": evidence_id,
        "source_id": source_id,
        "kind": "passage",
        "locator": "Abstract",
        "description": {"en": description},
        "method": "abstract_review",
        "context": {"reviewed_at": retrieved_at},
        "provenance": {"origin": "ai_generated", "method": "abstract_review"},
    }
    return item


def build_evidence_link(evidence_id: str, statement_id: str, link_id: str,
                        stance: str, note: str | None = None) -> dict:
    if stance not in {"supports", "contradicts", "contextual", "undercuts"}:
        raise ValueError("Invalid evidence stance.")
    if not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", x or "")
               for x in (evidence_id, statement_id, link_id)):
        raise ValueError("Evidence, statement, and link IDs must be valid.")
    link = {"id": link_id, "evidence_id": evidence_id,
            "statement_id": statement_id, "stance": stance}
    if _clean_text(note):
        link["note"] = _clean_text(note, 1000)
    return link


def validate_research_proposal(proposal: dict, graph: dict) -> list[str]:
    """Conservative referential checks; callers must also run the KG schema validator."""
    errors = []
    candidate = {key: list(value) if isinstance(value, list) else value
                 for key, value in graph.items()}
    for collection in ("sources", "evidence_items", "evidence_links", "statements"):
        additions = proposal.get(collection, [])
        if not isinstance(additions, list):
            errors.append(f"{collection} must be a list.")
            continue
        existing = candidate.get(collection, [])
        ids = {x.get("id") for x in existing if isinstance(x, dict)}
        for item in additions:
            if not isinstance(item, dict) or not item.get("id"):
                errors.append(f"{collection} contains a record without an ID.")
                continue
            if item["id"] in ids:
                errors.append(f"Duplicate ID in {collection}: {item['id']}")
            ids.add(item["id"])
        candidate[collection] = existing + additions
    source_ids = {x.get("id") for x in candidate.get("sources", []) if isinstance(x, dict)}
    evidence_ids = {x.get("id") for x in candidate.get("evidence_items", []) if isinstance(x, dict)}
    statement_ids = {x.get("id") for x in candidate.get("statements", []) if isinstance(x, dict)}
    for item in proposal.get("evidence_items", []):
        if isinstance(item, dict) and item.get("source_id") not in source_ids:
            errors.append(f"Evidence item references missing source: {item.get('source_id')}")
    for item in proposal.get("evidence_links", []):
        if not isinstance(item, dict):
            continue
        if item.get("evidence_id") not in evidence_ids:
            errors.append(f"Evidence link references missing evidence: {item.get('evidence_id')}")
        if item.get("statement_id") not in statement_ids:
            errors.append(f"Evidence link references missing statement: {item.get('statement_id')}")
    return errors
