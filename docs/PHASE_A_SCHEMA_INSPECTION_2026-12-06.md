# Phase A — Schema inspection record

**Date:** 2026-12-06  
**Project:** Knowledge Graph 2.0 Draft 1  
**Purpose:** Preserve the first Colab inspection of the actual schema location and reference-graph record shapes before implementing external scholarly-source adapters.

## Confirmed file location

`/content/knowledge_graph_2/schemas/knowledge_graph_schema_2_0_draft_1.json`

## Confirmed collection definitions

The top-level schema properties define these collections as arrays referencing the following definitions:

| Collection | Schema reference |
|---|---|
| `sources` | `#/$defs/source` |
| `evidence_items` | `#/$defs/evidenceItem` |
| `evidence_links` | `#/$defs/evidenceLink` |
| `statements` | `#/$defs/statement` |

The inspection output confirmed the collection-to-definition references. It did **not** print the full contents of those four definitions; their required fields, allowed values, and validation constraints still need direct inspection.

## Reference-graph counts and sample records

The reference graph contained:
- `sources`: 1 record
- `evidence_items`: 2 records
- `evidence_links`: 3 records
- `statements`: 11 records

### Source example

```json
{
  "id": "src.synthetic_reference",
  "type": "test_fixture",
  "title": "Synthetic architecture-test source",
  "authors": [
    "Knowledge Graph 2.0 test fixture"
  ],
  "year": 2026,
  "notes": "Fictional source record. Not a real publication."
}
```

This is explicitly a fictional test fixture, not a scholarly publication.

### Evidence-item example

```json
{
  "id": "ev.synthetic_table_a",
  "source_id": "src.synthetic_reference",
  "kind": "table",
  "locator": "Table A, row 1 (fictional)",
  "description": {
    "en": "Synthetic measurement record supporting mass claim A for validator testing.",
    "de": "Synthetischer Messdatensatz als Testbeleg für Massenbehauptung A."
  },
  "method": "fictional measurement protocol",
  "context": {
    "sample_id": "synthetic_sample_A"
  },
  "observed_at": "2026-11-24T17:00:00Z"
}
```

### Evidence-link example

```json
{
  "id": "el.a.supports",
  "evidence_id": "ev.synthetic_table_a",
  "statement_id": "s.mass_claim_a",
  "stance": "supports"
}
```

This demonstrates an explicit link from an evidence item to a specific statement, with a stance value of `supports`.

### Statement example

```json
{
  "id": "s.transcription",
  "subject_id": "n.pre_mrna_x",
  "predicate": "transcribed_from",
  "object": {
    "kind": "node",
    "node_id": "n.gene_x"
  },
  "assertion_kind": "fact",
  "polarity": "positive",
  "model_ids": [
    "m.protein_biosynthesis_model"
  ],
  "provenance": {
    "origin": "system_generated",
    "method": "synthetic_fixture",
    "recorded_at": "2026-11-24T18:00:00Z"
  }
}
```

## Implications for external research integration

1. A source record and an evidence item are separate records; the evidence item references its source through `source_id`.
2. Evidence is connected to a claim at statement level through `evidence_links`, using `evidence_id`, `statement_id`, and `stance`.
3. The statement example is subject–predicate–object based and carries assertion, polarity, model membership, and provenance fields.
4. The example source is synthetic. It must not be used as a template for claiming that a real publication has been retrieved or verified.
5. The actual field constraints and controlled vocabularies must be read from `$defs/source`, `$defs/evidenceItem`, `$defs/evidenceLink`, and `$defs/statement` before implementing record construction.

## Next Phase A inspection

Retrieve and inspect the complete four `$defs` definitions, plus any referenced nested definitions and relevant vocabularies. Then map Crossref and Europe PMC metadata to the real schema without inventing fields or weakening validation.

**Audit status:** Initial collection references and example record shapes captured. Full definition-level schema audit remains incomplete. No graph data was changed by this inspection.
