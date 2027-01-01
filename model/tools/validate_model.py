#!/usr/bin/env python3
"""Formal structural, semantic, conjunction, and physical-provenance validator for SRM v1.1 models."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

KIND_TO_STRATUM: dict[str, str] = {
    "WorldActor": "L0_WORLD",
    "WorldArtifactOrPhenomenon": "L0_WORLD",
    "WorldConvention": "L0_WORLD",
    "Purpose": "L1_PURPOSE",
    "Responsibility": "L2_RESPONSIBILITY",
    "InformationRepresentation": "L2_RESPONSIBILITY",
    "Guarantee": "L3_GUARANTEE",
    "Capability": "L4_CAPABILITY",
    "DesignConstruct": "L5_DESIGN",
    "DesignDecision": "L5_DESIGN",
    "ImplementationUnit": "L6_IMPLEMENTATION",
    "Evidence": "TRANSVERSE",
    "Assumption": "TRANSVERSE",
    "ThreatOrFailureMode": "TRANSVERSE",
    "EpistemicFinding": "TRANSVERSE",
}

KIND_TO_PREFIX: dict[str, str] = {
    "WorldActor": "WLD-ACT-",
    "WorldArtifactOrPhenomenon": "WLD-PHN-",
    "WorldConvention": "WLD-CNV-",
    "Purpose": "PUR-",
    "Responsibility": "RSP-",
    "InformationRepresentation": "REP-",
    "Guarantee": "GRT-",
    "Capability": "CAP-",
    "DesignConstruct": "DSN-",
    "DesignDecision": "ADR-",
    "ImplementationUnit": "IMP-",
    "Evidence": "EVD-",
    "Assumption": "ASM-",
    "ThreatOrFailureMode": "THR-",
    "EpistemicFinding": "FND-",
}

EPISTEMIC_STATUSES = {"DECLARED", "OBSERVED_EXECUTABLE", "INFERRED", "HYPOTHETICAL", "UNKNOWN", "CONTRADICTED"}
SATISFACTION_POSTURES = {"UNASSESSED", "PARTIALLY_SUPPORTED", "VERIFIED_IN_SCOPE", "REFUTED"}
CAUSAL_ROLES = {"CONSTITUTIVE_NECESSARY", "ACCELERATING_OPTIMIZATION", "DEFENSIVE_REDUNDANT"}
PREDICATES = {
    "represents",
    "derivesFromAuthority",
    "motivates",
    "assumesResponsibilityFor",
    "stewards",
    "requires",
    "guarantees",
    "decomposesInto",
    "contributesTo",
    "implements",
    "dependsOn",
    "inducesGuarantee",
    "constrainsGuarantee",
    "introducesThreat",
    "mitigates",
    "threatens",
    "conditions",
    "verifies",
    "supports",
    "contradicts",
    "highlightsFinding",
}
SOURCE_KINDS = {
    "DOMAIN_CONTEXT",
    "NORMATIVE_SPEC",
    "ARCHITECTURE_DOC",
    "PRODUCTION_CODE",
    "SQL_MIGRATION_OR_SCHEMA",
    "RUNTIME_CONFIG",
    "TEST_CODE",
    "QUALIFICATION_REPORT",
    "DEBT_REGISTER",
    "ANALYST_DEDUCTION",
}

NODE_ID_RE = re.compile(r"^[A-Z]{3}(-[A-Z0-9]+)*-[a-z0-9-]+$")
REL_ID_RE = re.compile(r"^REL-[a-z0-9-]+$")

ALLOWED_TOP_KEYS = {"schemaVersion", "metadata", "nodes", "relations", "scenarios", "conventions"}
ALLOWED_NODE_KEYS = {
    "id",
    "stratum",
    "kind",
    "title",
    "description",
    "domainTags",
    "epistemicStatus",
    "discoveryOrigin",
    "provenance",
    "satisfactionPosture",
    "validityEnvelope",
    "attributes",
}
ALLOWED_REL_KEYS = {
    "id",
    "predicate",
    "source",
    "target",
    "causalRole",
    "rationale",
    "epistemicStatus",
    "provenance",
}
ALLOWED_PROV_KEYS = {
    "sourceKind",
    "repository",
    "path",
    "revision",
    "startLine",
    "endLine",
    "symbol",
    "workingTreeState",
    "note",
}


def _try_jsonschema_validation(model: dict[str, Any], schema_path: Path | None) -> list[str]:
    if schema_path is None:
        return []
    if not schema_path.is_file():
        return [f"[SCHEMA] Schema file not found: {schema_path}"]
    try:
        schema_obj = json.loads(schema_path.read_text(encoding="utf-8"))
    except Exception as exc:  # pragma: no cover
        return [f"[SCHEMA] Invalid JSON in schema file {schema_path}: {exc}"]

    try:
        import jsonschema  # type: ignore
    except ImportError:
        return []

    validator_cls = getattr(jsonschema, "Draft202012Validator", None)
    if validator_cls is None:  # pragma: no cover
        return []
    validator = validator_cls(schema_obj)
    errors: list[str] = []
    for err in sorted(validator.iter_errors(model), key=lambda e: list(e.path)):
        loc = ".".join(str(p) for p in err.path) or "<root>"
        errors.append(f"[JSONSCHEMA] {loc}: {err.message}")
    return errors


def _validate_provenance_list(
    owner_id: str,
    epistemic_status: str,
    provenance: Any,
    subject_root: Path | None,
    context_root: Path | None,
    line_count_cache: dict[Path, int],
) -> list[str]:
    errors: list[str] = []
    if not isinstance(provenance, list):
        return [f"[INV-PROV-1] {owner_id}: 'provenance' must be a list."]

    if epistemic_status in {"DECLARED", "OBSERVED_EXECUTABLE", "INFERRED", "CONTRADICTED"} and len(provenance) == 0:
        errors.append(
            f"[INV-PROV-1] {owner_id}: epistemicStatus='{epistemic_status}' requires at least one ProvenanceRef."
        )

    for idx, pref in enumerate(provenance):
        tag = f"{owner_id}.provenance[{idx}]"
        if not isinstance(pref, dict):
            errors.append(f"[INV-PROV-1] {tag}: must be an object.")
            continue
        extra = set(pref.keys()) - ALLOWED_PROV_KEYS
        if extra:
            errors.append(f"[SCHEMA] {tag}: unexpected keys {sorted(extra)}.")
        sk = pref.get("sourceKind")
        if sk not in SOURCE_KINDS:
            errors.append(f"[SCHEMA] {tag}: invalid sourceKind='{sk}'.")
            continue

        rel_path = pref.get("path")
        note = pref.get("note")
        if sk == "ANALYST_DEDUCTION":
            if not (isinstance(note, str) and note.strip()):
                errors.append(f"[INV-PROV-1] {tag}: ANALYST_DEDUCTION requires a non-empty 'note'.")
        else:
            if not (isinstance(rel_path, str) and rel_path.strip()):
                errors.append(f"[INV-PROV-1] {tag}: sourceKind='{sk}' requires a non-empty 'path'.")

        start_line = pref.get("startLine")
        end_line = pref.get("endLine")
        if start_line is not None and (not isinstance(start_line, int) or start_line < 1):
            errors.append(f"[INV-PROV-1] {tag}: startLine must be an integer >= 1.")
        if end_line is not None and (not isinstance(end_line, int) or end_line < 1):
            errors.append(f"[INV-PROV-1] {tag}: endLine must be an integer >= 1.")
        if isinstance(start_line, int) and isinstance(end_line, int) and end_line < start_line:
            errors.append(f"[INV-PROV-1] {tag}: endLine ({end_line}) < startLine ({start_line}).")

        if isinstance(rel_path, str) and rel_path.strip():
            repo_kind = pref.get("repository", "subject")
            base_root = context_root if repo_kind == "context" else subject_root
            if base_root is not None:
                target_path = (base_root / rel_path).resolve()
                if not target_path.exists():
                    errors.append(
                        f"[INV-PROV-1] {tag}: referenced path '{rel_path}' does not exist under {base_root}."
                    )
                elif target_path.is_file() and (isinstance(start_line, int) or isinstance(end_line, int)):
                    if target_path not in line_count_cache:
                        content = target_path.read_text(encoding="utf-8", errors="replace")
                        line_count_cache[target_path] = len(content.splitlines()) or 1
                    max_lines = line_count_cache[target_path]
                    if isinstance(start_line, int) and start_line > max_lines:
                        errors.append(
                            f"[INV-PROV-1] {tag}: startLine {start_line} exceeds file length {max_lines} ({rel_path})."
                        )
                    if isinstance(end_line, int) and end_line > max_lines:
                        errors.append(
                            f"[INV-PROV-1] {tag}: endLine {end_line} exceeds file length {max_lines} ({rel_path})."
                        )
    return errors


def validate_model_dict(
    model: Any,
    schema_path: Path | None = None,
    subject_root: Path | None = None,
    context_root: Path | None = None,
) -> tuple[list[str], dict[str, Any]]:
    """Validate an SRM v1.1 dictionary and return (errors, summary_stats)."""
    errors: list[str] = []
    if not isinstance(model, dict):
        return ["[SCHEMA] Root document must be a JSON object."], {}

    errors.extend(_try_jsonschema_validation(model, schema_path))

    missing_top = {"schemaVersion", "metadata", "nodes", "relations"} - set(model.keys())
    if missing_top:
        errors.append(f"[SCHEMA] Missing required root properties: {sorted(missing_top)}.")
    extra_top = set(model.keys()) - ALLOWED_TOP_KEYS
    if extra_top:
        errors.append(f"[SCHEMA] Unexpected root properties: {sorted(extra_top)}.")

    if model.get("schemaVersion") not in {"1.1.0", "1.2.0"}:
        errors.append(f"[SCHEMA] schemaVersion must be '1.1.0' or '1.2.0', got '{model.get('schemaVersion')}'.")

    meta = model.get("metadata")
    if not isinstance(meta, dict):
        errors.append("[SCHEMA] 'metadata' must be an object.")
    else:
        for req in ("modelId", "solutionName", "generatedAt", "subjectRepository", "methodologyVersion"):
            if req not in meta:
                errors.append(f"[SCHEMA] metadata missing required field '{req}'.")
        subj = meta.get("subjectRepository")
        if not isinstance(subj, dict):
            errors.append("[SCHEMA] metadata.subjectRepository must be an object.")
        else:
            for sreq in ("name", "gitRevision", "readOnlyVerified"):
                if sreq not in subj:
                    errors.append(f"[SCHEMA] metadata.subjectRepository missing '{sreq}'.")

    raw_nodes = model.get("nodes")
    raw_rels = model.get("relations")
    if not isinstance(raw_nodes, list) or len(raw_nodes) == 0:
        errors.append("[SCHEMA] 'nodes' must be a non-empty list.")
        return errors, {}
    if not isinstance(raw_rels, list):
        errors.append("[SCHEMA] 'relations' must be a list.")
        return errors, {}

    nodes_by_id: dict[str, dict[str, Any]] = {}
    seen_ids: set[str] = set()
    line_count_cache: dict[Path, int] = {}

    # 1. Validate Nodes
    for idx, node in enumerate(raw_nodes):
        if not isinstance(node, dict):
            errors.append(f"[SCHEMA] nodes[{idx}] must be an object.")
            continue
        nid = node.get("id")
        if not isinstance(nid, str) or not NODE_ID_RE.match(nid):
            errors.append(f"[INV-ID-1] nodes[{idx}]: invalid node id '{nid}'.")
            continue
        if nid in seen_ids:
            errors.append(f"[INV-ID-1] Duplicate identifier '{nid}'.")
            continue
        seen_ids.add(nid)
        nodes_by_id[nid] = node

        extra_n = set(node.keys()) - ALLOWED_NODE_KEYS
        if extra_n:
            errors.append(f"[SCHEMA] {nid}: unexpected keys {sorted(extra_n)}.")

        for req in ("stratum", "kind", "title", "description", "epistemicStatus", "provenance"):
            if req not in node:
                errors.append(f"[SCHEMA] {nid}: missing required field '{req}'.")

        kind = node.get("kind")
        stratum = node.get("stratum")
        if kind not in KIND_TO_STRATUM:
            errors.append(f"[INV-STRAT-1] {nid}: unknown kind '{kind}'.")
        else:
            expected_stratum = KIND_TO_STRATUM[kind]
            if stratum != expected_stratum:
                errors.append(
                    f"[INV-STRAT-1] {nid}: kind '{kind}' belongs to '{expected_stratum}', got '{stratum}'."
                )
            expected_prefix = KIND_TO_PREFIX[kind]
            if not nid.startswith(expected_prefix):
                errors.append(
                    f"[INV-ID-1] {nid}: kind '{kind}' must use prefix '{expected_prefix}'."
                )

        ep = node.get("epistemicStatus")
        if ep not in EPISTEMIC_STATUSES:
            errors.append(f"[SCHEMA] {nid}: invalid epistemicStatus '{ep}'.")
        else:
            errors.extend(
                _validate_provenance_list(
                    nid, ep, node.get("provenance"), subject_root, context_root, line_count_cache
                )
            )

        attrs = node.get("attributes") or {}
        if not isinstance(attrs, dict):
            errors.append(f"[SCHEMA] {nid}: 'attributes' must be an object.")
            attrs = {}

        # INV-CONJ-1: Responsibility uncoveredResidual when assessed
        if kind == "Responsibility":
            r_posture = node.get("satisfactionPosture")
            if r_posture is not None:
                if r_posture not in SATISFACTION_POSTURES:
                    errors.append(f"[SCHEMA] {nid}: invalid satisfactionPosture '{r_posture}'.")
                elif r_posture != "UNASSESSED" and not isinstance(attrs.get("uncoveredResidual"), list):
                    errors.append(
                        f"[INV-CONJ-1] {nid}: assessed Responsibility (satisfactionPosture='{r_posture}') "
                        f"must explicitly declare attributes.uncoveredResidual (list)."
                    )

        # INV-REP-1: InformationRepresentation
        if kind == "InformationRepresentation":
            stage = attrs.get("representationStage")
            if stage not in {"ACQUISITION_ACT", "AUTHORITATIVE_STATE", "DERIVED_PROJECTION"}:
                errors.append(
                    f"[INV-REP-1] {nid}: InformationRepresentation requires valid attributes.representationStage."
                )
            auth = attrs.get("authorityPolicy")
            if not (isinstance(auth, str) and auth.strip()):
                errors.append(
                    f"[INV-REP-1] {nid}: InformationRepresentation requires non-empty attributes.authorityPolicy."
                )

        # INV-L6-1 (SRM v1.2): ImplementationUnit anchorRole when schemaVersion == 1.2.0
        if kind == "ImplementationUnit" and model.get("schemaVersion") == "1.2.0":
            ar = attrs.get("anchorRole")
            if ar not in {"CAUSAL_ANCHOR", "STRUCTURAL_CONTAINER"}:
                errors.append(
                    f"[INV-L6-1] {nid}: ImplementationUnit in SRM 1.2.0 requires attributes.anchorRole "
                    f"in {{'CAUSAL_ANCHOR', 'STRUCTURAL_CONTAINER'}}."
                )

        # Evidence attributes & INV-CONJ-4
        if kind == "Evidence":
            ev_kind = attrs.get("evidenceKind")
            if not ev_kind:
                errors.append(f"[INV-ASSUR-1] {nid}: Evidence requires attributes.evidenceKind.")
            if not (isinstance(attrs.get("falsifiedProperty"), str) and attrs["falsifiedProperty"].strip()):
                errors.append(f"[INV-ASSUR-1] {nid}: Evidence requires non-empty attributes.falsifiedProperty.")
            ha = attrs.get("harnessAssumptions")
            if not (isinstance(ha, list) and len(ha) > 0):
                errors.append(f"[INV-ASSUR-1] {nid}: Evidence requires non-empty attributes.harnessAssumptions list.")
            if ev_kind and ev_kind != "BENCHMARK_OR_QUALIFICATION_DOSSIER":
                t_mechs = attrs.get("testedMechanismIds")
                if not (isinstance(t_mechs, list) and len(t_mechs) > 0):
                    errors.append(
                        f"[INV-CONJ-4] {nid}: Evidence (kind='{ev_kind}') requires non-empty attributes.testedMechanismIds."
                    )

        # Guarantee attributes, INV-ASSUR-1 & INV-CONJ-2
        if kind == "Guarantee":
            for greq in ("guaranteeCategory", "guaranteeOrigin", "modality"):
                if not attrs.get(greq):
                    errors.append(f"[INV-ASSUR-1] {nid}: Guarantee requires attributes.{greq}.")
            if ep != "UNKNOWN":
                vc = attrs.get("violationCondition")
                if not (isinstance(vc, str) and vc.strip()):
                    errors.append(
                        f"[INV-CONJ-2] {nid}: non-UNKNOWN Guarantee requires non-empty attributes.violationCondition."
                    )
            posture = node.get("satisfactionPosture")
            if posture not in SATISFACTION_POSTURES:
                errors.append(f"[INV-ASSUR-1] {nid}: Guarantee requires a valid satisfactionPosture.")
            else:
                if ep == "UNKNOWN" and posture in {"PARTIALLY_SUPPORTED", "VERIFIED_IN_SCOPE"}:
                    errors.append(
                        f"[INV-ASSUR-1] {nid}: an UNKNOWN Guarantee cannot claim satisfactionPosture='{posture}'."
                    )
                if posture in {"PARTIALLY_SUPPORTED", "VERIFIED_IN_SCOPE"}:
                    env = node.get("validityEnvelope")
                    if not isinstance(env, dict):
                        errors.append(
                            f"[INV-ASSUR-1] {nid}: satisfactionPosture='{posture}' requires validityEnvelope."
                        )
                    else:
                        if not (isinstance(env.get("scope"), str) and env["scope"].strip()):
                            errors.append(f"[INV-ASSUR-1] {nid}: validityEnvelope.scope must be non-empty.")
                        if not isinstance(env.get("preconditions"), list):
                            errors.append(f"[INV-ASSUR-1] {nid}: validityEnvelope.preconditions must be a list.")
                        if not isinstance(env.get("limits"), list):
                            errors.append(f"[INV-ASSUR-1] {nid}: validityEnvelope.limits must be a list.")

    # Cross-check attribute ID arrays (subjectIds, testedMechanismIds, eliminatedThreatIds)
    for nid, node in nodes_by_id.items():
        attrs = node.get("attributes") or {}
        if not isinstance(attrs, dict):
            continue
        for ref_list_key in ("subjectIds", "testedMechanismIds", "eliminatedThreatIds"):
            ref_list = attrs.get(ref_list_key)
            if isinstance(ref_list, list):
                for ref_id in ref_list:
                    if ref_id not in nodes_by_id:
                        errors.append(
                            f"[INV-REF-1] {nid}.attributes.{ref_list_key}: referenced node '{ref_id}' does not exist."
                        )

    # 2. Validate Relations & build adjacency structures
    decomp_adj: dict[str, list[str]] = {nid: [] for nid in nodes_by_id}
    incoming_evidence_by_guarantee: dict[str, list[str]] = {nid: [] for nid in nodes_by_id}
    contradiction_linked_nodes: set[str] = set()

    for idx, rel in enumerate(raw_rels):
        if not isinstance(rel, dict):
            errors.append(f"[SCHEMA] relations[{idx}] must be an object.")
            continue
        rid = rel.get("id")
        if not isinstance(rid, str) or not REL_ID_RE.match(rid):
            errors.append(f"[INV-ID-1] relations[{idx}]: invalid relation id '{rid}'.")
            continue
        if rid in seen_ids:
            errors.append(f"[INV-ID-1] Duplicate identifier '{rid}'.")
            continue
        seen_ids.add(rid)

        extra_r = set(rel.keys()) - ALLOWED_REL_KEYS
        if extra_r:
            errors.append(f"[SCHEMA] {rid}: unexpected keys {sorted(extra_r)}.")

        pred = rel.get("predicate")
        if pred not in PREDICATES:
            errors.append(f"[SCHEMA] {rid}: unknown predicate '{pred}'.")

        c_role = rel.get("causalRole")
        if c_role is not None and c_role not in CAUSAL_ROLES:
            errors.append(f"[INV-CONJ-3] {rid}: invalid causalRole '{c_role}'.")
        if pred == "guarantees" and c_role not in CAUSAL_ROLES:
            errors.append(
                f"[INV-CONJ-3] {rid}: predicate='guarantees' requires causalRole in {sorted(CAUSAL_ROLES)}."
            )

        src = rel.get("source")
        tgt = rel.get("target")
        if src not in nodes_by_id:
            errors.append(f"[INV-REF-1] {rid}: source '{src}' does not exist in nodes.")
        if tgt not in nodes_by_id:
            errors.append(f"[INV-REF-1] {rid}: target '{tgt}' does not exist in nodes.")

        ep = rel.get("epistemicStatus")
        if ep not in EPISTEMIC_STATUSES:
            errors.append(f"[SCHEMA] {rid}: invalid epistemicStatus '{ep}'.")
        else:
            errors.extend(
                _validate_provenance_list(
                    rid, ep, rel.get("provenance"), subject_root, context_root, line_count_cache
                )
            )

        if src in nodes_by_id and tgt in nodes_by_id:
            src_node = nodes_by_id[src]
            tgt_node = nodes_by_id[tgt]

            if pred == "decomposesInto":
                if src == tgt:
                    errors.append(f"[INV-DAG-1] {rid}: self-decomposition on '{src}' is forbidden.")
                elif src_node.get("stratum") != tgt_node.get("stratum"):
                    errors.append(
                        f"[INV-DAG-1] {rid}: decomposesInto must stay within one stratum "
                        f"({src}:{src_node.get('stratum')} -> {tgt}:{tgt_node.get('stratum')})."
                    )
                else:
                    decomp_adj[src].append(tgt)

            if pred in {"verifies", "supports"} and src_node.get("kind") == "Evidence":
                incoming_evidence_by_guarantee[tgt].append(src)

            if pred == "contradicts":
                contradiction_linked_nodes.add(src)
                contradiction_linked_nodes.add(tgt)

            if (
                pred == "highlightsFinding"
                and src_node.get("kind") == "EpistemicFinding"
                and (src_node.get("attributes") or {}).get("findingType") == "ACTIVE_CONTRADICTION"
            ):
                contradiction_linked_nodes.add(tgt)

    # 3. INV-DAG-1: Cycle check on decomposesInto
    color: dict[str, int] = {nid: 0 for nid in nodes_by_id}
    stack: list[str] = []

    def dfs(u: str) -> None:
        color[u] = 1
        stack.append(u)
        for v in decomp_adj.get(u, []):
            if color[v] == 1:
                cycle_start = stack.index(v)
                cycle_path = " -> ".join(stack[cycle_start:] + [v])
                errors.append(f"[INV-DAG-1] Cycle detected in decomposesInto: {cycle_path}.")
            elif color[v] == 0:
                dfs(v)
        stack.pop()
        color[u] = 2

    for nid in nodes_by_id:
        if color[nid] == 0:
            dfs(nid)

    # 4. Cross-node INV-ASSUR-1 & INV-CONTRA-1
    for nid, node in nodes_by_id.items():
        if node.get("kind") == "Guarantee" and node.get("satisfactionPosture") in {
            "PARTIALLY_SUPPORTED",
            "VERIFIED_IN_SCOPE",
        }:
            if not incoming_evidence_by_guarantee.get(nid):
                errors.append(
                    f"[INV-ASSUR-1] {nid}: satisfactionPosture='{node.get('satisfactionPosture')}' "
                    f"requires at least one incoming 'verifies' or 'supports' relation from an Evidence node."
                )

        if node.get("epistemicStatus") == "CONTRADICTED" and nid not in contradiction_linked_nodes:
            errors.append(
                f"[INV-CONTRA-1] {nid}: epistemicStatus='CONTRADICTED' must be linked via 'contradicts' "
                f"or targeted by an ACTIVE_CONTRADICTION EpistemicFinding."
            )

    # 5. Validate optional CausalScenarios (SRM v1.2)
    raw_scenarios = model.get("scenarios")
    if raw_scenarios is not None:
        if not isinstance(raw_scenarios, list):
            errors.append("[SCHEMA] 'scenarios' must be a list.")
        else:
            seen_scn: set[str] = set()
            for sidx, scn in enumerate(raw_scenarios):
                if not isinstance(scn, dict):
                    errors.append(f"[SCHEMA] scenarios[{sidx}] must be an object.")
                    continue
                sid = scn.get("id")
                if not isinstance(sid, str) or not sid.startswith("SCN-"):
                    errors.append(f"[INV-SCN-1] scenarios[{sidx}]: id must start with 'SCN-'.")
                    continue
                if sid in seen_scn:
                    errors.append(f"[INV-SCN-1] Duplicate scenario id '{sid}'.")
                seen_scn.add(sid)
                for ref_id in scn.get("involvedNodeIds") or []:
                    if ref_id not in nodes_by_id:
                        errors.append(f"[INV-SCN-1] {sid}.involvedNodeIds: unknown node '{ref_id}'.")
                steps = scn.get("steps") or []
                if len(steps) < 2:
                    errors.append(f"[INV-SCN-1] {sid}: requires at least 2 steps.")
                for step in steps:
                    for key in ("nodeId", "representationId", "guaranteeAtStakeId"):
                        val = step.get(key)
                        if val and val not in nodes_by_id:
                            errors.append(f"[INV-SCN-1] {sid} step {step.get('stepNumber')}: unknown {key} '{val}'.")

    # 6. Validate optional EngineeringConventions (SRM v1.2 guidelines)
    raw_conventions = model.get("conventions")
    if raw_conventions is not None:
        if not isinstance(raw_conventions, list):
            errors.append("[SCHEMA] 'conventions' must be a list.")
        else:
            seen_cnv: set[str] = set()
            for cidx, cnv in enumerate(raw_conventions):
                if not isinstance(cnv, dict):
                    errors.append(f"[SCHEMA] conventions[{cidx}] must be an object.")
                    continue
                cid = cnv.get("id")
                if not isinstance(cid, str) or not cid.startswith("CNV-"):
                    errors.append(f"[INV-CNV-1] conventions[{cidx}]: id must start with 'CNV-'.")
                    continue
                if cid in seen_cnv:
                    errors.append(f"[INV-CNV-1] Duplicate convention id '{cid}'.")
                seen_cnv.add(cid)
                for ref_id in cnv.get("relatedNodeIds") or []:
                    if ref_id not in nodes_by_id:
                        errors.append(f"[INV-CNV-1] {cid}.relatedNodeIds: unknown node '{ref_id}'.")
                errors.extend(
                    _validate_provenance_list(
                        cid, "INFERRED", cnv.get("provenance"), subject_root, context_root, line_count_cache
                    )
                )

    stats = {
        "nodeCount": len(nodes_by_id),
        "relationCount": len(raw_rels),
        "scenarioCount": len(raw_scenarios) if isinstance(raw_scenarios, list) else 0,
        "conventionCount": len(raw_conventions) if isinstance(raw_conventions, list) else 0,
        "strataCounts": {},
        "epistemicCounts": {},
    }
    for node in nodes_by_id.values():
        st = node.get("stratum", "INVALID")
        ep = node.get("epistemicStatus", "INVALID")
        stats["strataCounts"][st] = stats["strataCounts"].get(st, 0) + 1
        stats["epistemicCounts"][ep] = stats["epistemicCounts"].get(ep, 0) + 1

    return errors, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate an SRM v1.1 solution representation model.")
    parser.add_argument("--model", required=True, type=Path, help="Path to the SRM v1.1 JSON model.")
    parser.add_argument("--schema", type=Path, default=None, help="Optional path to JSON Schema.")
    parser.add_argument(
        "--verify-source-paths",
        type=Path,
        default=None,
        help="Root directory of the subject repository to verify referenced files and line numbers.",
    )
    parser.add_argument(
        "--context-root",
        type=Path,
        default=None,
        help="Root directory for provenance entries with repository='context'.",
    )
    args = parser.parse_args(argv)

    if not args.model.is_file():
        print(f"ERROR: Model file not found: {args.model}", file=sys.stderr)
        return 2

    try:
        model_data = json.loads(args.model.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: Failed to parse JSON from {args.model}: {exc}", file=sys.stderr)
        return 2

    errors, stats = validate_model_dict(
        model=model_data,
        schema_path=args.schema,
        subject_root=args.verify_source_paths,
        context_root=args.context_root,
    )

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)) for {args.model}:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"VALIDATION PASSED: {args.model.name} "
        f"({stats['nodeCount']} nodes, {stats['relationCount']} relations)"
    )
    print(f"  Strata distribution   : {json.dumps(stats['strataCounts'], sort_keys=True)}")
    print(f"  Epistemic distribution: {json.dumps(stats['epistemicCounts'], sort_keys=True)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
