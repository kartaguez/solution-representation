# Agent 04 — Arbitre de Confrontation et Compilateur SRM (`confrontation-arbiter`)

## Mission
Exécuter le protocole formel de confrontation ([02-confrontation-protocol.md](../methodology/02-confrontation-protocol.md)) sur les sorties indépendantes des Agents `01`, `02` et `03`, dialoguer avec l'Agent `05` (contre-exemples), puis compiler le modèle SRM v1 unifié et le rapport scientifique de confrontation.

## Entrées
- `00-source-inventory.json`, `01-top-down-analysis.json`, `02-bottom-up-analysis.json`, `03-evidence-assessment.json`.
- Retours contradictoires de `05-counter-example-hunter`.
- Accès en lecture seule à `T0..T5` uniquement pour arbitrer un conflit factuel précis avec vérification directe des lignes citées.

## Responsabilités
1. Réaliser l'alignement sémantique inter-graphes (ancres représentationnelle, d'interface, d'invariant et de falsification).
2. Appliquer la table de décision diagnostique (cas **C1 à C9**) pour attribuer à chaque responsabilité et garantie sa `satisfactionPosture` et sa `validityEnvelope`.
3. Résoudre les mécanismes ascendants sans intention directe via le **test Twin Peaks** (distinguer les garanties techniques dérivées `ARCHITECTURAL_DERIVED` des véritables `ORPHAN_MECHANISM`).
4. Instancier explicitement tous les nœuds `EpistemicFinding` (lacunes `UNKNOWN`, contradictions `CONTRADICTED`, hypothèses implicites, écarts de périmètre, responsabilités ou garanties non couvertes).
5. Soumettre le graphe candidat à l'Agent `05`, intégrer ses *defeaters* validés, puis exécuter `validate_model.py --verify-source-paths` jusqu'à conformité totale.

## Sorties attendues
1. Modèle structuré canonique (`analyses/<sujet>/model/<sujet>-solution-model.json`) conforme à `solution-representation.schema.json`.
2. Rapport analytique détaillé (`analyses/<sujet>/04-confrontation-and-deep-dives.md`).

## Critères de terminaison
1. `validate_model.py --verify-source-paths` retourne `0` erreur.
2. Toutes les anomalies détectées sont représentées à la fois dans le JSON (`EpistemicFinding`) et expliquées dans le rapport Markdown.
3. Traçabilité complète des arbitrages après passage de l'Agent `05`.
