# Évaluation Expérimentale A/B — `solution-representation-mcp` (V1) sur POCOMA

Date : `2027-01-01`
Script reproductible : [run_ab_metrics.mjs](run_ab_metrics.mjs)
Serveur testé : [server.js](../src/server.js) connecté en `stdio` sur [pocoma-solution-model.json](../../analyses/pocoma/model/pocoma-solution-model.json) (`SRM v1.2`, `252` nœuds, `535` relations, `4` scénarios) avec `--repo-root /Users/julien.guezennec/Dev/projects/pocoma`.

---

## 1. Synthèse quantitative des mesures (Sans MCP vs Avec MCP)

La colonne **Sans MCP (Baseline)** correspond au coût réel mesuré lors de l'exploration brute de POCOMA en Phase 3 (lecture de dizaines de fichiers Java, SQL, spécifications `SPEC-01..10`, tests et registres de dettes dans 43 modules Maven). La colonne **Avec MCP V1** correspond aux mesures exactes retournées par `run_ab_metrics.mjs` sur le serveur `stdio` réel.

| Tâche d'ingénierie sur POCOMA | Sans MCP (Exploration brute du dépôt) | Avec `solution-representation-mcp` (Mesuré) | Gain & Connaissances critiques remontées automatiquement |
| :--- | :--- | :--- | :--- |
| **Tâche A — Analyse d'impact asymétrique** (`NatsWakeupTransport` vs `JdbcConsumptionSlotStore` vs `ReadPot.java`) | 20–40 lectures de fichiers répartis sur 8+ modules (`~120k–250k` tokens), risque élevé de mettre NATS et PostgreSQL sur le même plan. | **3 appels**, **`203 ms`**, **`40,5 Ko` (~`10,1k` tokens)** | Distinction immédiate `DSN-nats-ephemeral-wakeup` (`OPTIMIZATION_ONLY`) vs `DSN-two-tier-lease-and-slot-fencing` (`CONSTITUTIVE_NECESSARY`) + remontée des 4 anomalies sur `ReadPot.java` (dont `CE-01` et la contradiction `503`/`404`). |
| **Tâche B — Cadrage d'évolution** (Propositions de remboursement + correction `404`/`503` `minVersion`) | Lecture croisée de `SPEC-01`, `SPEC-04`, `api.md`, `queries.md`, `domain-pot`, `ReadPot.java` (`~150k+` tokens). | **3 appels**, **`200 ms`**, **`31,5 Ko` (~`7,9k` tokens)** | Remonte instantanément `RSP-propose-reimbursement-settlements = REFUTED`, le *defeater* `CE-04` (croissance exponentielle des dénominateurs rationnels face à `ReadPot.fits()`), et les 3 étapes de `SCN-cross-projection-404-race` dont l'étape d'anomalie. |
| **Tâche C — Revue de risque pré-merge** (Chantier non commis `S1-00` & angles morts de preuve) | `git status` + lecture de 23 fichiers modifiés + croisement manuel avec `commands.md`, `AdmissionWakeupIsolationTest`, `ReadQuotaPostgresTest` (`~200k–350k` tokens). | **2 appels**, **`243 ms`**, **`105,3 Ko` (~`26,3k` tokens)** | Détection automatique des **23 fichiers non commis**, **64 nœuds touchés**, **3 contradictions actives**, **6 anomalies `HIGH/CRITICAL`** (dont l'oracle `409` de `S1-00`, `BLIND-01` et `BLIND-02`) et **3 zones `UNKNOWN`**. |

---

## 2. Enseignements qualitatifs et limites mesurées de la V1

### Ce qui fonctionne remarquablement bien
1. **Réduction de 12× à 25× du coût de contexte** pour orienter un agent de codage avant toute édition, avec une latence sub-seconde (`~200–243 ms` par scénario).
2. **Garantie d'honnêteté épistémique (`EXACT_MATCH` / `HEAD_MATCH_DIRTY_DRIFT`)** : le test de dérive Git démontre que dès qu'un fichier référencé est modifié après le gel du modèle, `epistemicEnvelope.staleWarning` passe à `true` et identifie le fichier concerné.
3. **Zéro divergence Humain ↔ IA** : le serveur MCP et le navigateur Phase 4 exécutent exactement le même code [prototype/src/graphEngine.js](../../prototype/src/graphEngine.js).

### Limites observées et optimisations ciblées pour une V1.1
1. **Compacité sur les diffs larges (`Task C` = `26,3k` tokens)** : lorsque `srm_check_diff_impact` porte sur 23 fichiers modifiés et que `srm_epistemic_radar` retourne `category="ALL"`, le volume JSON atteint ~`105 Ko`. Ajouter un mode `summaryOnly: true` / pagination par sévérité réduirait la charge sous `4k` tokens.
2. **Granularité des fichiers non indexés** : si un agent appelle `srm_context_for_files` sur un fichier utilitaire interne qui ne figure dans aucune `ProvenanceRef`, seule la règle de repli par module Maven (`IMP-MOD-<module>`) s'active. D'où l'intérêt, en Horizon 1 (Phase 5), d'alimenter l'index `L6` par parsing statique déterministe (AST/LSP).
3. **Lecture seule (V1)** : le serveur détecte la dérive (`STALE_WARNING`), mais ne ré-exécute pas encore de mise à jour incrémentale du modèle après un commit (chantier V2).
