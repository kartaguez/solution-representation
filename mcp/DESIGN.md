# Spécification d'Architecture — Serveur MCP `solution-representation-mcp` (V1)

Version : `1.0.0` (compatible **SRM v1.2**)
Décision de référence : **DC-8** ([DECISIONS.md](../DECISIONS.md))
Moteur partagé : [prototype/src/graphEngine.js](../prototype/src/graphEngine.js)

---

## 1. Positionnement et Principes de Conception

Le serveur **`solution-representation-mcp`** expose la représentation structurée d'une solution logicielle (tout fichier JSON conforme à `srm-v1.2.schema.json`) à des agents IA de développement, d'audit ou d'architecture via le protocole **Model Context Protocol (MCP)** sur transport **`stdio`**.

### Règles de conception (V1)
1. **Vues décisionnelles bornées, jamais de dump brut** : chaque outil retourne un objet JSON compact, hiérarchisé et directement exploitable par un agent sous contrainte de fenêtre de contexte.
2. **Enveloppe d'honnêteté épistémique systématique** : chaque réponse inclut le bloc `epistemicEnvelope` précisant l'état de fraîcheur du modèle vis-à-vis du dépôt cible (`FRESH`, `OVERLAY_MATCH`, `STALE_DRIFT_DETECTED` ou `UNVERIFIED_NO_REPO`), afin qu'un agent ne prenne jamais une connaissance obsolète pour acquise.
3. **Un seul moteur de vérité Humain ↔ IA** : toutes les traversées téléologiques, le radar épistémique et le calcul *Blast Radius* s'appuient directement sur `prototype/src/graphEngine.js`.
4. **Lecture seule absolue** : aucune mutation ni du modèle SRM ni du dépôt cible.

---

## 2. Catalogue des 7 Outils MCP (`Tools`)

| Outil | Entrées | Réponse décisionnelle fournie à l'agent |
| :--- | :--- | :--- |
| **`srm_context_for_files`** | `paths: string[]` (chemins relatifs ou sous-chaînes de fichiers du dépôt) | Point d'entrée principal *avant édition* : nœuds ancrés sur ces fichiers, téléologie agrégée (*pourquoi ils existent*), garanties en jeu (`CONSTITUTIVE_NECESSARY` vs `ACCELERATING_OPTIMIZATION`), scénarios causaux impliqués, anomalies/contradictions actives et statut de fraîcheur fichier par fichier. |
| **`srm_why_exists`** | `nodeId: string` | Chaîne téléologique ascendante (`L6 → L2 → L1 → L0`), responsabilités avec leur `uncoveredResidual`, propriétés soutenues/menacées et preuves rattachées. |
| **`srm_blast_radius`** | `nodeId: string` | Propagation d'impact en cas de modification ou défaillance, séparant explicitement `constitutiveGuarantees` (risque de violation d'invariant) et `optimizationGuarantees` (latence uniquement), plus responsabilités et représentations touchées. |
| **`srm_guarantee_contract`** | `guaranteeId: string` | Contrat complet d'une garantie : `violationCondition`, `modality`, `satisfactionPosture`, `validityEnvelope` (`scope`, `preconditions`, `limits`, `residualDefeaters`), mécanismes constitutifs vs accélérateurs et preuves falsifiables avec `harnessAssumptions` et `residualGapVsEnvelope`. |
| **`srm_epistemic_radar`** | `minSeverity?: "CRITICAL"\|"HIGH"\|"MEDIUM"\|"LOW"`, `category?: "ALL"\|"CONTRADICTED"\|"UNKNOWN"\|"FINDINGS"\|"NON_VERIFIED"\|"IMPLICIT_ASSUMPTIONS"\|"OVERLAY"` | Vue priorisée des contradictions actives, zones `UNKNOWN`, anomalies de confrontation (`EpistemicFinding`), garanties non `VERIFIED_IN_SCOPE`, hypothèses implicites et assertions issues d'un overlay non commis. |
| **`srm_trace_scenario`** | `scenarioId?: string` (si omis, liste tous les scénarios) | Pas-à-pas ordonné d'un parcours causal multi-étapes (`CausalScenario`) mettant en évidence les étapes marquées `anomalyFlag: true`, les représentations traversées et les garanties en jeu. |
| **`srm_check_diff_impact`** | `changedPaths?: string[]` (si omis et `--repo-root` fourni, lit `git status --porcelain` en lecture seule) | Détection de dérive épistémique : assertions devenues `STALE`, ancres causales touchées, garanties constitutives vs optimisations impactées, preuves/tests potentiellement à relancer et alertes de dérive documentaire. |

---

## 3. Resources et Prompts MCP

### Resources (`Read-only URI`)
- `srm://model/summary` : métadonnées du modèle, distribution par strate et par statut épistémique, état de fraîcheur Git et liste des scénarios.
- `srm://radar/active` : synthèse JSON complète du radar épistémique actif.
- `srm://node/{id}` : fiche détaillée (téléologie + provenance) d'un nœud SRM.
- `srm://scenario/{id}` : détail pas-à-pas d'un parcours causal.

### Prompts (`Workflows guidés pour l'agent consommateur`)
- `pre-edit-safety-brief(target_files)` : instruit l'agent à appeler `srm_context_for_files`, `srm_blast_radius` et `srm_trace_scenario` avant toute modification de code.
- `pr-epistemic-review(changed_files)` : instruit l'agent à exécuter `srm_check_diff_impact` et `srm_epistemic_radar` pour produire une revue centrée sur les invariants, résidus non couverts et contradictions documentaires.

---

## 4. Contrat Anti-Staleness (Fraîcheur Git)

Au démarrage, le serveur accepte :
- `--model <path>` (obligatoire ou variable `SRM_MODEL_PATH`, défaut : `../analyses/pocoma/model/pocoma-solution-model.json`),
- `--repo-root <path>` (optionnel ou `SRM_REPO_ROOT`, permettant la vérification live en lecture seule de `git rev-parse HEAD`, `git status --porcelain` et de l'empreinte SHA-256).

États possibles de `epistemicEnvelope.freshnessStatus` :
- `EXACT_MATCH` : `HEAD` et empreinte SHA-256 `(HEAD + status + diff)` strictement identiques au modèle compilé ;
- `HEAD_MATCH_DIRTY_DRIFT` : même `HEAD`, mais le working tree diffère de l'empreinte du modèle (les fichiers divergents sont listés) ;
- `HEAD_DIVERGED` : le dépôt a avancé sur un autre commit que `metadata.subjectRepository.gitRevision` (`git diff --name-only <modelRev>..HEAD` marque automatiquement les nœuds concernés `STALE`) ;
- `UNVERIFIED_NO_REPO` : aucun `--repo-root` fourni ou répertoire non Git.

---

## 5. Protocole d'Évaluation Expérimentale A/B sur POCOMA

Afin de mesurer objectivement l'intérêt du MCP sur des tâches réelles d'ingénierie, trois tâches sont conduites en lecture seule sur POCOMA :
1. **Tâche A (Analyse d'impact asymétrique)** : évaluer les conséquences réelles d'une panne/modification sur `NatsWakeupTransport` vs `ReadPot.java` vs `JdbcConsumptionSlotStore.protectFinal`.
2. **Tâche B (Cadrage d'évolution)** : concevoir l'ajout des propositions de remboursement et la correction du `404`/`503` sur `minVersion` sans casser l'opacité ni les invariants rationnels.
3. **Tâche C (Revue de risque pré-merge)** : auditer le chantier local non commis `S1-00` et les angles morts de couverture avant intégration.

Pour chaque tâche, on compare la précision factuelle, la détection des *defeaters* (`CE-01`, `BLIND-01/02`, `S1-00`, `uncoveredResidual`), le respect des statuts épistémiques et le nombre de lectures nécessaires **sans MCP** vs **avec MCP**.
