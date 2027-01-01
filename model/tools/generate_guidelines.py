#!/usr/bin/env python3
"""Deterministic, domain-agnostic generator producing an Engineering Evolution Guidelines
Markdown document ('l'esprit du code') directly from any SRM v1.2 JSON model."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

CATEGORY_LABELS: dict[str, str] = {
    "ARCHITECTURE_BOUNDARY": "1. Frontières d'Architecture et Dépendances Modulaires",
    "DOMAIN_MATH_AND_TYPES": "2. Modèle Domaine, Types et Arithmétique",
    "PERSISTENCE_AND_TX": "3. Persistance, Transactions et Autorité des Données",
    "CONCURRENCY_AND_ASYNC": "4. Asynchronisme, Concurrence et Cohérence de Lecture",
    "SECURITY_AND_PRIVACY": "5. Sécurité, Identification et Confidentialité",
    "RUNTIME_AND_CONFIG": "6. Assemblage Runtime, Budgets Ressources et Configuration",
    "VERIFICATION_AND_TESTS": "7. Politique de Vérification et Discipline de Test",
}

ENFORCEMENT_BADGE: dict[str, str] = {
    "EXPLICIT_ENFORCED_BY_TEST": "EXPLICITE — Gardé par test automatisé",
    "EXPLICIT_IN_SPEC": "EXPLICITE — Spécifié normativement",
    "IMPLICIT_CODE_IDIOM": "IMPLICITE — Idiome du code à préserver",
}


def render_guidelines_markdown(model: dict[str, Any]) -> str:
    meta = model.get("metadata") or {}
    repo = meta.get("subjectRepository") or {}
    nodes_by_id = {n["id"]: n for n in model.get("nodes", [])}
    conventions = model.get("conventions") or []
    decisions = [n for n in model.get("nodes", []) if n.get("kind") == "DesignDecision"]

    lines: list[str] = [
        f"# Guidelines d'Évolution et Conventions d'Ingénierie — {meta.get('solutionName', 'Solution')}",
        "",
        f"> Généré automatiquement depuis le modèle SRM `{meta.get('modelId')}` (`schemaVersion: {model.get('schemaVersion')}`, Git `{str(repo.get('gitRevision', ''))[:10]}`).",
        "> Ce document explicite les choix structurants et les conventions explicites ou implicites (« l'esprit du code ») que toute évolution doit respecter afin d'éviter la dette architecturale et les régressions silencieuses.",
        "",
    ]

    if decisions:
        lines.append("## Décisions Structurantes d'Architecture (ADR) à ne pas contredire")
        lines.append("")
        for d in decisions:
            attrs = d.get("attributes") or {}
            lines.append(f"- **`{d['id']}` — {d['title']}** : {d['description']}")
            if attrs.get("tradeoffs"):
                lines.append(f"  - *Compromis assumé* : {attrs['tradeoffs']}")
        lines.append("")

    by_cat: dict[str, list[dict[str, Any]]] = {}
    for c in conventions:
        by_cat.setdefault(c.get("category", "OTHER"), []).append(c)

    for cat_key, cat_label in CATEGORY_LABELS.items():
        items = by_cat.get(cat_key)
        if not items:
            continue
        lines.append(f"## {cat_label}")
        lines.append("")
        for c in items:
            badge = ENFORCEMENT_BADGE.get(c.get("enforcementStatus", ""), c.get("enforcementStatus", ""))
            lines.append(f"### `{c['id']}` — {c['title']}")
            lines.append(f"- **Statut** : `{badge}`")
            if c.get("appliesToScopes"):
                lines.append(f"- **Périmètres concernés** : {', '.join(f'`{s}`' for s in c['appliesToScopes'])}")
            lines.append(f"- **Règle impérative** : {c['rule']}")
            lines.append(f"- **Pourquoi (justification téléologique)** : {c['rationale']}")
            if c.get("doExamples"):
                lines.append("- **À FAIRE (dans l'esprit du code)** :")
                for ex in c["doExamples"]:
                    lines.append(f"  - {ex}")
            if c.get("dontExamples"):
                lines.append("- **À PROSCRIRE (source de dette / violation)** :")
                for ex in c["dontExamples"]:
                    lines.append(f"  - {ex}")
            rel_nodes = [
                f"`{nid}` ({nodes_by_id[nid]['title']})"
                for nid in c.get("relatedNodeIds", [])
                if nid in nodes_by_id
            ]
            if rel_nodes:
                lines.append(f"- **Éléments SRM associés** : {', '.join(rel_nodes)}")
            prov_refs = [
                f"`{p['path']}`" + (f":{p['startLine']}-{p.get('endLine', p['startLine'])}" if p.get("startLine") else "")
                for p in c.get("provenance", [])
                if p.get("path")
            ]
            if prov_refs:
                lines.append(f"- **Ancrage dépôt** : {', '.join(prov_refs)}")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Engineering Evolution Guidelines Markdown from an SRM v1.2 model.")
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    model = json.loads(args.model.read_text(encoding="utf-8"))
    md = render_guidelines_markdown(model)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(md, encoding="utf-8")
    print(f"Generated {args.output} ({len(model.get('conventions', []))} conventions, {len(md)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
