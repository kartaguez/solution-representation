#!/usr/bin/env python3
"""Unit tests for SRM v1.1 formal, semantic, and conjunction validator."""

from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

from validate_model import validate_model_dict

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schema" / "solution-representation.schema.json"


def make_valid_clinical_fixture() -> dict:
    """Build a valid SRM v1.1 miniature model from a non-POCOMA domain (clinical prescription)."""
    return {
        "schemaVersion": "1.2.0",
        "metadata": {
            "modelId": "clinical-rx-demo",
            "solutionName": "ClinicalRx Guard",
            "summary": "Synthetic clinical prescription safety model testing SRM v1.1 generality.",
            "generatedAt": "2026-12-31T18:20:00Z",
            "methodologyVersion": "1.1.0",
            "subjectRepository": {
                "name": "clinical-rx",
                "gitRevision": "1234567890abcdef",
                "readOnlyVerified": True,
            },
        },
        "nodes": [
            {
                "id": "WLD-ACT-physician",
                "stratum": "L0_WORLD",
                "kind": "WorldActor",
                "title": "Médecin prescripteur",
                "description": "Praticien habilité émettant une prescription thérapeutique.",
                "epistemicStatus": "DECLARED",
                "provenance": [{"sourceKind": "DOMAIN_CONTEXT", "repository": "context", "path": "spec.md", "startLine": 1, "endLine": 2}],
            },
            {
                "id": "PUR-safe-dosing",
                "stratum": "L1_PURPOSE",
                "kind": "Purpose",
                "title": "Prévenir les surdosages médicamenteux",
                "description": "Empêcher l'administration d'une dose cumulée toxique.",
                "epistemicStatus": "DECLARED",
                "provenance": [{"sourceKind": "NORMATIVE_SPEC", "path": "spec.md", "startLine": 1, "endLine": 3}],
            },
            {
                "id": "RSP-verify-daily-ceiling",
                "stratum": "L2_RESPONSIBILITY",
                "kind": "Responsibility",
                "title": "Contrôler le plafond posologique journalier",
                "description": "Vérifier toute nouvelle ordonnance vis-à-vis des prises actives sur 24h.",
                "epistemicStatus": "DECLARED",
                "satisfactionPosture": "VERIFIED_IN_SCOPE",
                "provenance": [{"sourceKind": "NORMATIVE_SPEC", "path": "spec.md", "startLine": 2, "endLine": 3}],
                "attributes": {
                    "coverageSummary": "Plafond 24h couvert sur les ordonnances internes.",
                    "uncoveredResidual": ["Automédication du patient hors établissement non connue du registre"],
                },
            },
            {
                "id": "REP-active-prescription-ledger",
                "stratum": "L2_RESPONSIBILITY",
                "kind": "InformationRepresentation",
                "title": "Registre d'autorité des prescriptions actives",
                "description": "État transactionnel faisant foi des ordonnances validées.",
                "epistemicStatus": "DECLARED",
                "provenance": [{"sourceKind": "NORMATIVE_SPEC", "path": "spec.md", "startLine": 2, "endLine": 3}],
                "attributes": {
                    "representationStage": "AUTHORITATIVE_STATE",
                    "authorityPolicy": "Seul le registre SQL transactionnel signé par un praticien fait foi.",
                    "fidelityObligations": ["Conservation exacte des milligrammes en entiers"],
                },
            },
            {
                "id": "GRT-no-24h-overdose",
                "stratum": "L3_GUARANTEE",
                "kind": "Guarantee",
                "title": "Non-dépassement de la dose maximale sur 24h glissantes",
                "description": "Aucune prescription admise ne porte le cumul 24h au-delà du seuil moléculaire.",
                "epistemicStatus": "DECLARED",
                "satisfactionPosture": "VERIFIED_IN_SCOPE",
                "validityEnvelope": {
                    "scope": "Prescriptions enregistrées dans l'établissement courant",
                    "preconditions": ["Poids du patient renseigné et à jour"],
                    "limits": ["Ne couvre pas l'automédication hors établissement"],
                },
                "provenance": [{"sourceKind": "NORMATIVE_SPEC", "path": "spec.md", "startLine": 1, "endLine": 3}],
                "attributes": {
                    "guaranteeCategory": "INVARIANT",
                    "guaranteeOrigin": "DOMAIN_PRIMARY",
                    "modality": "CONDITIONAL",
                    "violationCondition": "Deux prescriptions actives sur 24h pour un même patient ont une somme en microgrammes > seuil maximal.",
                    "subjectIds": ["REP-active-prescription-ledger"],
                },
            },
            {
                "id": "CAP-admit-prescription",
                "stratum": "L4_CAPABILITY",
                "kind": "Capability",
                "title": "Admettre et valider une prescription médicale",
                "description": "Opération domaine enregistrant une prescription après contrôle posologique.",
                "epistemicStatus": "INFERRED",
                "provenance": [{"sourceKind": "PRODUCTION_CODE", "path": "dosing.py", "startLine": 1, "endLine": 4}],
            },
            {
                "id": "DSN-serializable-patient-lock",
                "stratum": "L5_DESIGN",
                "kind": "DesignConstruct",
                "title": "Verrouillage pessimiste par dossier patient",
                "description": "Sérialise les ajouts concurrents d'ordonnances pour un même patient.",
                "epistemicStatus": "INFERRED",
                "provenance": [{"sourceKind": "PRODUCTION_CODE", "path": "dosing.py", "startLine": 1, "endLine": 4}],
            },
            {
                "id": "IMP-dosing-guard",
                "stratum": "L6_IMPLEMENTATION",
                "kind": "ImplementationUnit",
                "title": "Module dosing.py",
                "description": "Implémentation de la garde posologique.",
                "epistemicStatus": "OBSERVED_EXECUTABLE",
                "provenance": [{"sourceKind": "PRODUCTION_CODE", "path": "dosing.py", "startLine": 1, "endLine": 4, "workingTreeState": "COMMITTED_HEAD"}],
                "attributes": {"unitType": "MODULE", "anchorRole": "CAUSAL_ANCHOR"},
            },
            {
                "id": "EVD-test-concurrent-rx",
                "stratum": "TRANSVERSE",
                "kind": "Evidence",
                "title": "Test d'intégration de prescriptions concurrentes",
                "description": "Vérifie qu'une double soumission parallèle au-dessus du plafond rejette la seconde.",
                "epistemicStatus": "INFERRED",
                "provenance": [{"sourceKind": "TEST_CODE", "path": "test_dosing.py", "startLine": 1, "endLine": 3}],
                "attributes": {
                    "evidenceKind": "INTEGRATION_TEST",
                    "falsifiedProperty": "Deux transactions concurrentes dépassant ensemble le plafond 24h réussissent toutes deux.",
                    "harnessAssumptions": ["Base PostgreSQL locale unique"],
                    "testedMechanismIds": ["DSN-serializable-patient-lock", "IMP-dosing-guard"],
                    "residualGapVsEnvelope": "Ne teste pas une réplication multi-maître inter-sites.",
                },
            },
        ],
        "relations": [
            {
                "id": "REL-physician-motivates-safe-dosing",
                "predicate": "motivates",
                "source": "WLD-ACT-physician",
                "target": "PUR-safe-dosing",
                "epistemicStatus": "DECLARED",
                "provenance": [{"sourceKind": "NORMATIVE_SPEC", "path": "spec.md", "startLine": 1, "endLine": 2}],
            },
            {
                "id": "REL-purpose-motivates-rsp",
                "predicate": "motivates",
                "source": "PUR-safe-dosing",
                "target": "RSP-verify-daily-ceiling",
                "epistemicStatus": "DECLARED",
                "provenance": [{"sourceKind": "NORMATIVE_SPEC", "path": "spec.md", "startLine": 1, "endLine": 3}],
            },
            {
                "id": "REL-rsp-stewards-ledger",
                "predicate": "stewards",
                "source": "RSP-verify-daily-ceiling",
                "target": "REP-active-prescription-ledger",
                "epistemicStatus": "DECLARED",
                "provenance": [{"sourceKind": "NORMATIVE_SPEC", "path": "spec.md", "startLine": 2, "endLine": 3}],
            },
            {
                "id": "REL-rsp-requires-grt",
                "predicate": "requires",
                "source": "RSP-verify-daily-ceiling",
                "target": "GRT-no-24h-overdose",
                "epistemicStatus": "DECLARED",
                "provenance": [{"sourceKind": "NORMATIVE_SPEC", "path": "spec.md", "startLine": 2, "endLine": 3}],
            },
            {
                "id": "REL-dsn-guarantees-grt-directly",
                "predicate": "guarantees",
                "source": "DSN-serializable-patient-lock",
                "target": "GRT-no-24h-overdose",
                "causalRole": "CONSTITUTIVE_NECESSARY",
                "epistemicStatus": "INFERRED",
                "provenance": [{"sourceKind": "PRODUCTION_CODE", "path": "dosing.py", "startLine": 1, "endLine": 4}],
            },
            {
                "id": "REL-dsn-contributes-cap",
                "predicate": "contributesTo",
                "source": "DSN-serializable-patient-lock",
                "target": "CAP-admit-prescription",
                "epistemicStatus": "INFERRED",
                "provenance": [{"sourceKind": "PRODUCTION_CODE", "path": "dosing.py", "startLine": 1, "endLine": 4}],
            },
            {
                "id": "REL-imp-implements-dsn",
                "predicate": "implements",
                "source": "IMP-dosing-guard",
                "target": "DSN-serializable-patient-lock",
                "epistemicStatus": "INFERRED",
                "provenance": [{"sourceKind": "PRODUCTION_CODE", "path": "dosing.py", "startLine": 1, "endLine": 4}],
            },
            {
                "id": "REL-evd-verifies-grt",
                "predicate": "verifies",
                "source": "EVD-test-concurrent-rx",
                "target": "GRT-no-24h-overdose",
                "epistemicStatus": "INFERRED",
                "provenance": [{"sourceKind": "TEST_CODE", "path": "test_dosing.py", "startLine": 1, "endLine": 3}],
            },
        ],
        "scenarios": [
            {
                "id": "SCN-concurrent-dosing-rejection",
                "title": "Rejet de double prescription concurrente dépassant le plafond 24h",
                "description": "Deux médecins prescrivent simultanément pour le même patient.",
                "scenarioKind": "ASYNC_RACE",
                "involvedNodeIds": ["WLD-ACT-physician", "REP-active-prescription-ledger", "GRT-no-24h-overdose", "IMP-dosing-guard"],
                "steps": [
                    {"stepNumber": 1, "actorOrComponent": "Médecin A", "nodeId": "WLD-ACT-physician", "action": "Soumet une dose de 60% du plafond", "observedOutcome": "Verrou patient acquis, prescription enregistrée", "representationId": "REP-active-prescription-ledger"},
                    {"stepNumber": 2, "actorOrComponent": "Médecin B", "nodeId": "IMP-dosing-guard", "action": "Soumet concurremment 50% du plafond", "observedOutcome": "Sérialisé puis rejeté (cumul 110% > 100%)", "guaranteeAtStakeId": "GRT-no-24h-overdose"}
                ]
            }
        ],
    }


class ValidateModelTests(unittest.TestCase):
    def test_valid_fixture_passes_with_physical_path_verification(self) -> None:
        model = make_valid_clinical_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "spec.md").write_text("L1\nL2\nL3\n", encoding="utf-8")
            (root / "dosing.py").write_text("a=1\nb=2\nc=3\nd=4\n", encoding="utf-8")
            (root / "test_dosing.py").write_text("t1\nt2\nt3\n", encoding="utf-8")

            errors, stats = validate_model_dict(
                model, schema_path=SCHEMA_PATH, subject_root=root, context_root=root
            )
            self.assertEqual(errors, [])
            self.assertEqual(stats["nodeCount"], 9)
            self.assertEqual(stats["relationCount"], 8)

    def test_rejects_missing_conjunction_operators_v1_1(self) -> None:
        model = make_valid_clinical_fixture()
        # 1. Remove uncoveredResidual from assessed Responsibility
        del model["nodes"][2]["attributes"]["uncoveredResidual"]
        # 2. Remove violationCondition from Guarantee
        del model["nodes"][4]["attributes"]["violationCondition"]
        # 3. Remove causalRole from guarantees relation
        for r in model["relations"]:
            if r["predicate"] == "guarantees":
                del r["causalRole"]
        # 4. Remove testedMechanismIds from Evidence
        del model["nodes"][8]["attributes"]["testedMechanismIds"]

        errors, _ = validate_model_dict(model, schema_path=SCHEMA_PATH)
        self.assertTrue(any("INV-CONJ-1" in e for e in errors), errors)
        self.assertTrue(any("INV-CONJ-2" in e for e in errors), errors)
        self.assertTrue(any("INV-CONJ-3" in e for e in errors), errors)
        self.assertTrue(any("INV-CONJ-4" in e for e in errors), errors)

    def test_rejects_missing_provenance_on_declared_or_inferred(self) -> None:
        model = make_valid_clinical_fixture()
        model["nodes"][0]["provenance"] = []
        errors, _ = validate_model_dict(model, schema_path=SCHEMA_PATH)
        self.assertTrue(any("INV-PROV-1" in e for e in errors), errors)

    def test_rejects_verified_guarantee_without_evidence_or_envelope(self) -> None:
        model = make_valid_clinical_fixture()
        model["relations"] = [r for r in model["relations"] if r["predicate"] != "verifies"]
        del model["nodes"][4]["validityEnvelope"]
        errors, _ = validate_model_dict(model, schema_path=SCHEMA_PATH)
        self.assertTrue(any("validityEnvelope" in e for e in errors), errors)
        self.assertTrue(any("Evidence" in e for e in errors), errors)

    def test_rejects_cycle_and_cross_stratum_in_decomposes_into(self) -> None:
        model = make_valid_clinical_fixture()
        cap2 = copy.deepcopy(model["nodes"][5])
        cap2["id"] = "CAP-sub-check"
        model["nodes"].append(cap2)
        prov = [{"sourceKind": "ANALYST_DEDUCTION", "note": "cycle test"}]
        model["relations"].extend(
            [
                {
                    "id": "REL-c1-c2",
                    "predicate": "decomposesInto",
                    "source": "CAP-admit-prescription",
                    "target": "CAP-sub-check",
                    "epistemicStatus": "HYPOTHETICAL",
                    "provenance": prov,
                },
                {
                    "id": "REL-c2-c1",
                    "predicate": "decomposesInto",
                    "source": "CAP-sub-check",
                    "target": "CAP-admit-prescription",
                    "epistemicStatus": "HYPOTHETICAL",
                    "provenance": prov,
                },
                {
                    "id": "REL-cross-stratum",
                    "predicate": "decomposesInto",
                    "source": "PUR-safe-dosing",
                    "target": "CAP-sub-check",
                    "epistemicStatus": "HYPOTHETICAL",
                    "provenance": prov,
                },
            ]
        )
        errors, _ = validate_model_dict(model, schema_path=SCHEMA_PATH)
        self.assertTrue(any("Cycle detected" in e for e in errors), errors)
        self.assertTrue(any("stay within one stratum" in e for e in errors), errors)

    def test_rejects_unlinked_contradicted_node(self) -> None:
        model = make_valid_clinical_fixture()
        model["nodes"][1]["epistemicStatus"] = "CONTRADICTED"
        errors, _ = validate_model_dict(model, schema_path=SCHEMA_PATH)
        self.assertTrue(any("INV-CONTRA-1" in e for e in errors), errors)

    def test_rejects_out_of_bounds_line_number_on_disk(self) -> None:
        model = make_valid_clinical_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "spec.md").write_text("only_one_line\n", encoding="utf-8")
            (root / "dosing.py").write_text("1\n2\n3\n4\n", encoding="utf-8")
            (root / "test_dosing.py").write_text("1\n2\n3\n", encoding="utf-8")
            errors, _ = validate_model_dict(model, subject_root=root, context_root=root)
            self.assertTrue(any("exceeds file length" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
