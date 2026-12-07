"""Offline unit tests for scholarly_source_adapter.py; no network access."""
import unittest
from unittest.mock import patch
import json

import scholarly_source_adapter as adapter


class NormalizationTests(unittest.TestCase):
    def test_doi_normalization(self):
        self.assertEqual(adapter.normalize_doi("https://doi.org/10.XY/ABC"), "10.xy/abc")
        self.assertIsNone(adapter.normalize_doi(" "))

    def test_crossref_missing_fields_and_author_forms(self):
        record = adapter.normalize_crossref({
            "DOI": "10.1234/ABC",
            "title": ["  A   study "],
            "author": [
                {"given": "Ada", "family": "Lovelace"},
                {"name": "Research Group"},
                {"given": "", "family": ""},
            ],
            "issued": {"date-parts": [[2024]]},
        }, retrieved_at="2026-12-07T00:00:00+00:00")
        self.assertEqual(record["title"], "A study")
        self.assertEqual(record["authors"], ["Ada Lovelace", "Research Group"])
        self.assertEqual(record["year"], 2024)
        self.assertEqual(record["identifiers"]["doi"], "10.1234/abc")
        self.assertIsNone(record["abstract"])
        self.assertEqual(record["retrieved_at"], "2026-12-07T00:00:00+00:00")

    def test_crossref_date_fallback_and_xml_abstract(self):
        record = adapter.normalize_crossref({
            "published-online": {"date-parts": [[2021, 4, 2]]},
            "abstract": "<jats:p>Evidence <jats:italic>from</jats:italic> study.</jats:p>",
        })
        self.assertEqual(record["year"], 2021)
        self.assertEqual(record["abstract"], "Evidence from study.")

    def test_europe_pmc_flags_and_year_fallback(self):
        record = adapter.normalize_europe_pmc({
            "source": "MED", "id": "123", "pmid": "123",
            "pmcid": "PMC456", "doi": "10.2/xyz",
            "firstPublicationDate": "2020-03-01",
            "authorString": "A. Author et al.",
            "isOpenAccess": "Y", "isPreprint": "unknown",
        })
        self.assertEqual(record["year"], 2020)
        self.assertEqual(record["provider_record_id"], "MED:123")
        self.assertEqual(record["authors"], ["A. Author et al."])
        self.assertTrue(record["is_open_access"])
        self.assertIsNone(record["is_preprint"])

    def test_deduplicate_only_exact_doi(self):
        a = adapter.normalize_crossref({"DOI": "10.1/abc", "title": ["Same title"]})
        b = adapter.normalize_europe_pmc({"doi": "https://doi.org/10.1/ABC", "title": "Same title", "pmid": "9"})
        c = adapter.normalize_europe_pmc({"source": "MED", "id": "10", "title": "Same title"})
        result = adapter.deduplicate_publications([a, b, c])
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["identifiers"]["pmid"], "9")

    def test_draft1_source_mapping_omits_unsupported_fields(self):
        record = adapter.normalize_crossref({
            "DOI": "10.5555/test", "title": ["A paper"],
            "author": [{"given": "A", "family": "B"}],
            "issued": {"date-parts": [[2022]]}, "publisher": "Publisher",
        })
        mapped = adapter.map_publication_to_source(record, {"nodes": [], "sources": []})
        source = mapped["source"]
        self.assertEqual(source["type"], "publication")
        self.assertEqual(source["year"], 2022)
        self.assertNotIn("journal_title", source)
        self.assertNotIn("pmid", source)
        self.assertFalse(mapped["existing"])

    def test_id_collision_outside_sources_is_rejected(self):
        record = {"provider": "crossref", "provider_record_id": "x",
                  "identifiers": {"doi": "10.1/collision"}, "title": "Paper"}
        source_id = adapter._stable_source_id(record)
        with self.assertRaises(ValueError):
            adapter.map_publication_to_source(record, {
                "nodes": [{"id": source_id}], "sources": []
            })

    def test_evidence_requires_explicit_review_and_valid_stance(self):
        item = adapter.build_abstract_evidence_item(
            "src.paper", "ev.paper.abstract",
            "The abstract reports the measured association.",
            "2026-12-07T00:00:00Z"
        )
        link = adapter.build_evidence_link(
            item["id"], "s.claim", "el.paper.claim", "contextual"
        )
        self.assertEqual(item["locator"], "Abstract")
        self.assertEqual(link["stance"], "contextual")
        with self.assertRaises(ValueError):
            adapter.build_evidence_link("e", "s", "l", "proves")

    def test_proposal_references_must_resolve(self):
        graph = {
            "sources": [], "evidence_items": [], "evidence_links": [],
            "statements": [{"id": "s.claim"}],
        }
        proposal = {
            "sources": [{"id": "src.paper"}],
            "evidence_items": [{"id": "ev.paper", "source_id": "src.paper"}],
            "evidence_links": [{"id": "el.paper", "evidence_id": "ev.paper",
                                "statement_id": "s.missing"}],
        }
        errors = adapter.validate_research_proposal(proposal, graph)
        self.assertTrue(any("missing statement" in e for e in errors))

    def test_abstract_keeps_formulas_and_separates_blocks(self):
        record = adapter.normalize_crossref({
            "abstract": "<h4>Background</h4><p>H<sub>2</sub>O and Ca<sup>2+</sup>.</p><p>Next.</p>",
        })
        self.assertEqual(record["abstract"], "Background H2O and Ca2+. Next.")

    def test_core_record_nested_fields_and_preprint_source(self):
        record = adapter.normalize_europe_pmc({
            "source": "PPR", "id": "PPR1",
            "journalInfo": {"volume": "7", "issue": "2", "journal": {"title": "J"}},
            "pubTypeList": {"pubType": ["Preprint"]},
        })
        self.assertEqual((record["journal_title"], record["volume"], record["issue"]), ("J", "7", "2"))
        self.assertEqual(record["publication_type"], "Preprint")
        self.assertTrue(record["is_preprint"])

    def test_core_fetch_returns_abstract_and_checks_identity(self):
        reply = {"resultList": {"result": [
            {"source": "MED", "id": "9", "pmid": "9", "abstractText": "Text."}
        ]}}
        wanted = {"provider": "crossref", "identifiers": {"pmid": "9", "doi": None}}
        with patch.object(adapter, "_request_json", return_value=reply) as request:
            self.assertEqual(adapter.fetch_europe_pmc_core(wanted)["abstract"], "Text.")
            self.assertIn("resultType=core", request.call_args[0][0])
            other = {"identifiers": {"pmid": "8"}}
            self.assertIsNone(adapter.fetch_europe_pmc_core(other))

    def test_existing_source_with_same_doi_is_reused(self):
        existing = {"id": "src.manual", "type": "publication",
                    "title": "A paper", "doi": "https://doi.org/10.5555/TEST"}
        record = adapter.normalize_crossref({"DOI": "10.5555/test", "title": ["A paper"]})
        mapped = adapter.map_publication_to_source(record, {"sources": [existing]})
        self.assertTrue(mapped["existing"])
        self.assertEqual(mapped["source"]["id"], "src.manual")

    def test_request_response_size_limit(self):
        class FakeResponse:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, n): return b'{"ok":true}'
        with patch.object(adapter, "urlopen", return_value=FakeResponse()):
            self.assertEqual(adapter._request_json("https://example.invalid")["ok"], True)

        class LargeResponse(FakeResponse):
            def read(self, n): return b"x" * (n + 1)
        with patch.object(adapter, "urlopen", return_value=LargeResponse()):
            with self.assertRaises(ValueError):
                adapter._request_json("https://example.invalid")


if __name__ == "__main__":
    unittest.main()
