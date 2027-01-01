# `solution-representation-mcp` (V1)

Serveur **Model Context Protocol (MCP)** en Node.js (`stdio`, lecture seule) exposant tout graphe **SRM v1.2** à des agents IA de développement, d'architecture ou d'audit, avec vérification de fraîcheur Git *anti-staleness*.

Il réutilise directement [prototype/src/graphEngine.js](../prototype/src/graphEngine.js) afin que les humains (navigateur Phase 4) et les agents IA (MCP) partagent strictement la même sémantique d'impact et d'assurance.

## Installation et tests

```bash
cd /Users/julien.guezennec/Dev/projects/solution-representation/mcp
npm install
npm test
```

## Exécution manuelle (`stdio`)

```bash
node src/server.js \
  --model /Users/julien.guezennec/Dev/projects/solution-representation/analyses/pocoma/model/pocoma-solution-model.json \
  --repo-root /Users/julien.guezennec/Dev/projects/pocoma
```

Variables d'environnement équivalentes : `SRM_MODEL_PATH`, `SRM_REPO_ROOT`.

## Exemple de configuration client MCP (Antigravity, Claude Desktop, Cursor…)

```json
{
  "mcpServers": {
    "pocoma-solution-representation": {
      "command": "node",
      "args": [
        "/Users/julien.guezennec/Dev/projects/solution-representation/mcp/src/server.js",
        "--model",
        "/Users/julien.guezennec/Dev/projects/solution-representation/analyses/pocoma/model/pocoma-solution-model.json",
        "--repo-root",
        "/Users/julien.guezennec/Dev/projects/pocoma"
      ]
    }
  }
}
```

## Outils, Ressources et Prompts exposés

- **7 Tools** : `srm_context_for_files`, `srm_why_exists`, `srm_blast_radius`, `srm_guarantee_contract`, `srm_epistemic_radar`, `srm_trace_scenario`, `srm_check_diff_impact`
- **4 Resources** : `srm://model/summary`, `srm://radar/active`, `srm://node/{id}`, `srm://scenario/{id}`
- **2 Prompts** : `pre-edit-safety-brief`, `pr-epistemic-review`

Voir [DESIGN.md](DESIGN.md) pour les contrats complets et [evaluation/ab-benchmark-pocoma.md](evaluation/ab-benchmark-pocoma.md) pour les résultats de l'évaluation expérimentale A/B sur POCOMA.
