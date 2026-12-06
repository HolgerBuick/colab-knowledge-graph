#!/usr/bin/env python3
"""Structural and semantic validator for Knowledge Graph 2.0 consolidated draft 1."""
from __future__ import annotations
import json
import sys
from pathlib import Path
from collections import defaultdict
from datetime import datetime
from jsonschema import Draft202012Validator, FormatChecker


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _parse_dt(value):
    if value is None:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _cycle_errors(edges, label):
    errors = []
    outgoing = defaultdict(list)
    for source, target in edges:
        outgoing[source].append(target)
    color = {}
    reported = set()

    def visit(node, stack):
        color[node] = 1
        stack.append(node)
        for nxt in outgoing.get(node, []):
            if color.get(nxt, 0) == 1:
                cycle = tuple(stack[stack.index(nxt):] + [nxt]) if nxt in stack else (node, nxt)
                if cycle not in reported:
                    errors.append(f"cycle in acyclic {label}: {' -> '.join(cycle)}")
                    reported.add(cycle)
            elif color.get(nxt, 0) == 0:
                visit(nxt, stack)
        stack.pop()
        color[node] = 2

    for node in list(outgoing):
        if color.get(node, 0) == 0:
            visit(node, [])
    return errors


def semantic_errors(graph):
    errors = []
    collections = {
        "node": graph.get("nodes", []),
        "statement": graph.get("statements", []),
        "source": graph.get("sources", []),
        "model": graph.get("models", []),
        "evidence_item": graph.get("evidence_items", []),
        "evidence_link": graph.get("evidence_links", []),
        "statement_relation": graph.get("statement_relations", []),
        "assessment": graph.get("assessments", []),
        "change_event": graph.get("change_log", []),
    }
    all_ids = {}
    for collection_name, records in collections.items():
        for record in records:
            rid = record.get("id")
            if not rid:
                continue  # JSON Schema will report the required-field error.
            if rid in all_ids:
                errors.append(f"duplicate global id '{rid}' in {collection_name}; already used by {all_ids[rid]}")
            else:
                all_ids[rid] = collection_name

    nodes = {x.get("id"): x for x in graph.get("nodes", []) if x.get("id")}
    statements = {x.get("id"): x for x in graph.get("statements", []) if x.get("id")}
    sources = {x.get("id"): x for x in graph.get("sources", []) if x.get("id")}
    models = {x.get("id"): x for x in graph.get("models", []) if x.get("id")}
    evidence_items = {x.get("id"): x for x in graph.get("evidence_items", []) if x.get("id")}
    evidence_links = {x.get("id"): x for x in graph.get("evidence_links", []) if x.get("id")}
    vocab = graph.get("vocabularies", {})
    meta = graph.get("meta", {})

    langs = set(meta.get("supported_languages", []))
    default_language = meta.get("default_language")
    if default_language not in langs:
        errors.append("meta.default_language must be included in meta.supported_languages")
    if default_language and default_language not in meta.get("title", {}):
        errors.append("meta.title must include the default language")

    # Vocabularies are extensible, but every declared cross-reference must resolve.
    predicates_vocab = vocab.get("predicates", {})
    for predicate_id, predicate_def in predicates_vocab.items():
        inverse = predicate_def.get("inverse_type")
        if inverse and inverse not in predicates_vocab:
            errors.append(f"predicate '{predicate_id}' references undefined inverse_type '{inverse}'")
        for kind in predicate_def.get("subject_kinds", []):
            if kind not in vocab.get("node_kinds", {}):
                errors.append(f"predicate '{predicate_id}' allows undefined subject kind '{kind}'")
        for kind in predicate_def.get("object_kinds", []):
            if kind not in vocab.get("node_kinds", {}):
                errors.append(f"predicate '{predicate_id}' allows undefined object kind '{kind}'")

    for collection_name in ("nodes", "statements", "models", "evidence_items"):
        for record in graph.get(collection_name, []):
            localized_fields = ("names", "descriptions", "disambiguation")
            for field in localized_fields:
                value = record.get(field)
                if isinstance(value, dict):
                    for language in value:
                        if language not in langs:
                            errors.append(f"{collection_name[:-1]} '{record.get('id')}' uses unsupported language '{language}' in {field}")
            if default_language and isinstance(record.get("names"), dict) and default_language not in record["names"]:
                errors.append(f"{collection_name[:-1]} '{record.get('id')}' names must include default language '{default_language}'")

    for node in graph.get("nodes", []):
        if node.get("kind") not in vocab.get("node_kinds", {}):
            errors.append(f"node '{node.get('id')}' uses undefined node kind '{node.get('kind')}'")
        scope = node.get("scope", {})
        for nid in scope.get("applies_to_node_ids", []):
            if nid not in nodes:
                errors.append(f"node '{node.get('id')}' scope references unknown node '{nid}'")
        for mid in scope.get("applies_to_model_ids", []):
            if mid not in models:
                errors.append(f"node '{node.get('id')}' scope references unknown model '{mid}'")
        origin = node.get("provenance", {}).get("origin")
        if origin and origin not in vocab.get("provenance_origins", {}):
            errors.append(f"node '{node.get('id')}' uses undefined provenance origin '{origin}'")

    for source in graph.get("sources", []):
        if source.get("type") not in vocab.get("source_types", {}):
            errors.append(f"source '{source.get('id')}' uses undefined source type '{source.get('type')}'")

    for model in graph.get("models", []):
        if model.get("kind") not in vocab.get("model_kinds", {}):
            errors.append(f"model '{model.get('id')}' uses undefined model kind '{model.get('kind')}'")
        for sid in model.get("assumption_statement_ids", []) + model.get("member_statement_ids", []):
            if sid not in statements:
                errors.append(f"model '{model.get('id')}' references unknown statement '{sid}'")
        for nid in model.get("step_node_ids", []):
            if nid not in nodes:
                errors.append(f"model '{model.get('id')}' references unknown step node '{nid}'")
        for srcid in model.get("source_ids", []):
            if srcid not in sources:
                errors.append(f"model '{model.get('id')}' references unknown source '{srcid}'")
        scope = model.get("scope", {})
        for nid in scope.get("applies_to_node_ids", []):
            if nid not in nodes:
                errors.append(f"model '{model.get('id')}' scope references unknown node '{nid}'")
        for mid in scope.get("applies_to_model_ids", []):
            if mid not in models:
                errors.append(f"model '{model.get('id')}' scope references unknown model '{mid}'")
        origin = model.get("provenance", {}).get("origin")
        if origin and origin not in vocab.get("provenance_origins", {}):
            errors.append(f"model '{model.get('id')}' uses undefined provenance origin '{origin}'")

    node_edges_by_predicate = defaultdict(list)
    provenance_edges = []
    for statement in graph.get("statements", []):
        sid = statement.get("id")
        subject_id = statement.get("subject_id")
        if subject_id not in nodes:
            errors.append(f"statement '{sid}' has unknown subject node '{subject_id}'")
        predicate = statement.get("predicate")
        predicate_def = vocab.get("predicates", {}).get(predicate)
        if predicate_def is None:
            errors.append(f"statement '{sid}' uses undefined predicate '{predicate}'")
            continue
        obj = statement.get("object", {})
        obj_kind = obj.get("kind") if isinstance(obj, dict) else None
        actual_mode = {"node": "node", "model": "model", "literal": "literal", "quantity": "quantity"}.get(obj_kind)
        required_mode = predicate_def.get("object_mode", "any")
        if required_mode not in ("any", actual_mode):
            errors.append(f"statement '{sid}' predicate '{predicate}' requires object mode '{required_mode}', got '{actual_mode}'")
        if obj_kind == "node":
            target_id = obj.get("node_id")
            if target_id not in nodes:
                errors.append(f"statement '{sid}' has unknown object node '{target_id}'")
            elif predicate_def.get("object_kinds") and nodes[target_id].get("kind") not in predicate_def["object_kinds"]:
                errors.append(f"statement '{sid}' object node kind '{nodes[target_id].get('kind')}' is not allowed for '{predicate}'")
            if subject_id in nodes and predicate_def.get("subject_kinds") and nodes[subject_id].get("kind") not in predicate_def["subject_kinds"]:
                errors.append(f"statement '{sid}' subject node kind '{nodes[subject_id].get('kind')}' is not allowed for '{predicate}'")
            if predicate_def.get("acyclic") is True and subject_id in nodes and target_id in nodes:
                node_edges_by_predicate[predicate].append((subject_id, target_id))
            if target_id == subject_id and predicate_def.get("allow_self") is not True:
                errors.append(f"statement '{sid}' is a self-connection for predicate '{predicate}' which does not allow self-links")
        elif obj_kind == "model":
            if obj.get("model_id") not in models:
                errors.append(f"statement '{sid}' has unknown object model '{obj.get('model_id')}'")
        elif obj_kind == "quantity":
            method_node = obj.get("measurement_method_node_id")
            if method_node and method_node not in nodes:
                errors.append(f"statement '{sid}' quantity references unknown measurement method node '{method_node}'")
        for mid in statement.get("model_ids", []):
            if mid not in models:
                errors.append(f"statement '{sid}' references unknown model '{mid}'")
        scope = statement.get("scope", {})
        for nid in scope.get("applies_to_node_ids", []):
            if nid not in nodes:
                errors.append(f"statement '{sid}' scope references unknown node '{nid}'")
        for mid in scope.get("applies_to_model_ids", []):
            if mid not in models:
                errors.append(f"statement '{sid}' scope references unknown model '{mid}'")
        for condition in scope.get("conditions", []):
            if condition.get("kind") == "expression":
                def walk_expr(expr):
                    if not isinstance(expr, dict):
                        return
                    if expr.get("kind") == "statement_value" and expr.get("statement_id") not in statements:
                        errors.append(f"statement '{sid}' condition references unknown statement '{expr.get('statement_id')}'")
                    for value in expr.values():
                        if isinstance(value, dict): walk_expr(value)
                        elif isinstance(value, list):
                            for item in value:
                                if isinstance(item, dict): walk_expr(item)
                walk_expr(condition.get("expression", {}))
        prov = statement.get("provenance", {})
        for parent_sid in prov.get("derived_from_statement_ids", []):
            if parent_sid not in statements:
                errors.append(f"statement '{sid}' provenance references unknown source statement '{parent_sid}'")
            else:
                provenance_edges.append((sid, parent_sid))
        origin = prov.get("origin")
        if origin and origin not in vocab.get("provenance_origins", {}):
            errors.append(f"statement '{sid}' uses undefined provenance origin '{origin}'")
        valid_time = statement.get("valid_time", {})
        try:
            start, end = _parse_dt(valid_time.get("start")), _parse_dt(valid_time.get("end"))
            if start and end and start > end:
                errors.append(f"statement '{sid}' has valid_time.start later than valid_time.end")
        except Exception:
            pass  # JSON Schema format validation reports malformed timestamps.

    for predicate, edges in node_edges_by_predicate.items():
        errors.extend(_cycle_errors(edges, f"node predicate '{predicate}'"))
    errors.extend(_cycle_errors(provenance_edges, "provenance derivation"))

    for evidence in graph.get("evidence_items", []):
        if evidence.get("source_id") not in sources:
            errors.append(f"evidence item '{evidence.get('id')}' references unknown source '{evidence.get('source_id')}'")
        if evidence.get("kind") not in vocab.get("evidence_kinds", {}):
            errors.append(f"evidence item '{evidence.get('id')}' uses undefined evidence kind '{evidence.get('kind')}'")
        origin = evidence.get("provenance", {}).get("origin")
        if origin and origin not in vocab.get("provenance_origins", {}):
            errors.append(f"evidence item '{evidence.get('id')}' uses undefined provenance origin '{origin}'")

    for link in graph.get("evidence_links", []):
        if link.get("evidence_id") not in evidence_items:
            errors.append(f"evidence link '{link.get('id')}' references unknown evidence item '{link.get('evidence_id')}'")
        if link.get("statement_id") not in statements:
            errors.append(f"evidence link '{link.get('id')}' references unknown statement '{link.get('statement_id')}'")

    relation_edges_by_type = defaultdict(list)
    relation_vocab = vocab.get("statement_relation_types", {})
    for relation in graph.get("statement_relations", []):
        rid = relation.get("id")
        a, b, rel_type = relation.get("from_statement_id"), relation.get("to_statement_id"), relation.get("type")
        if a not in statements:
            errors.append(f"statement relation '{rid}' references unknown from-statement '{a}'")
        if b not in statements:
            errors.append(f"statement relation '{rid}' references unknown to-statement '{b}'")
        rel_def = relation_vocab.get(rel_type)
        if rel_def is None:
            errors.append(f"statement relation '{rid}' uses undefined type '{rel_type}'")
        elif rel_def.get("acyclic") is True and a in statements and b in statements:
            relation_edges_by_type[rel_type].append((a, b))
    for rel_type, edges in relation_edges_by_type.items():
        errors.extend(_cycle_errors(edges, f"statement relation '{rel_type}'"))

    for assessment in graph.get("assessments", []):
        if assessment.get("statement_id") not in statements:
            errors.append(f"assessment '{assessment.get('id')}' references unknown statement '{assessment.get('statement_id')}'")
        for link_id in assessment.get("evidence_link_ids", []):
            if link_id not in evidence_links:
                errors.append(f"assessment '{assessment.get('id')}' references unknown evidence link '{link_id}'")
            elif evidence_links[link_id].get("statement_id") != assessment.get("statement_id"):
                errors.append(f"assessment '{assessment.get('id')}' references evidence link '{link_id}' for a different statement")

    change_events = graph.get("change_log", [])

    # Records may be deleted while their historical change events remain.
    # A deleted event acts as a tombstone for all earlier events of that record.
    deleted_records = {
        (event.get("record_type"), event.get("record_id"))
        for event in change_events
        if event.get("action") == "deleted"
    }

    for event in change_events:
        target_collection = {
            "node": nodes,
            "statement": statements,
            "source": sources,
            "model": models,
            "evidence_item": evidence_items,
            "evidence_link": evidence_links,
            "statement_relation": {
                x.get("id"): x
                for x in graph.get("statement_relations", [])
            },
            "assessment": {
                x.get("id"): x
                for x in graph.get("assessments", [])
            },
        }.get(event.get("record_type"), {})

        record_key = (event.get("record_type"), event.get("record_id"))

        if (
            event.get("record_id") not in target_collection
            and record_key not in deleted_records
        ):
            errors.append(
                f"change event '{event.get('id')}' references unknown "
                f"{event.get('record_type')} '{event.get('record_id')}'"
            )
    return errors


def validate(graph_path, schema_path):
    graph = load_json(graph_path)
    schema = load_json(schema_path)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = [f"JSON Schema at {'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}" for e in validator.iter_errors(graph)]
    errors.extend(f"Semantic: {e}" for e in semantic_errors(graph))
    return errors


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python validate_knowledge_graph_2.py GRAPH.json SCHEMA.json")
    problems = validate(sys.argv[1], sys.argv[2])
    if problems:
        print("VALIDATION FAILED")
        for problem in problems:
            print("-", problem)
        raise SystemExit(1)
    print("VALIDATION OK")
