# Journal des Décisions Conceptuelles et Méthodologiques (`DECISIONS.md`)

Ce document consigne les arbitrages structurants, les hypothèses de travail documentées et les questions ouvertes du projet **AI-powered Solution Representation**, conformément aux règles permanentes de [.agents/rules/analysis-principles.md](.agents/rules/analysis-principles.md).

---

## 1. Décisions conceptuelles structurantes ratifiées (Plan Directeur — 2026-12-31)

| ID | Objet | Décision ratifiée | Statut | Justification synthétique |
| :--- | :--- | :--- | :--- | :--- |
| **DC-1** | Topologie du métamodèle | **Hypergraphe orienté typé à strates épistémiques (`L0`–`L6`) avec boucles d'émergence (*Twin Peaks*)** | `RATIFIED` | La décomposition interne à une strate (`decomposesInto`) demeure un DAG strict, mais les choix d'architecture (`L5`) induisent légitimement des menaces, des contraintes et des garanties techniques dérivées (`L3`) irréductibles à un arbre descendant pur. |
| **DC-2** | Réification de la représentation et de l'autorité | **`InformationRepresentation` comme concept de première classe** | `RATIFIED` | Permet de distinguer formellement : (1) le référent du monde réel, (2) l'acte déclaratif ou d'observation, (3) l'enregistrement faisant autorité (`AuthoritativeRecord`) et (4) les projections dérivées (`DerivedRepresentation`) et leur régime de fraîcheur. |
| **DC-3** | Qualification épistémique orthogonale | **Séparation à 3 axes : `epistemicStatus` × `satisfactionPosture` × `validityEnvelope`** | `RATIFIED` | Interdit de confondre l'existence d'une assertion, l'existence d'un mécanisme et la satisfaction prouvée d'une garantie. Toute évaluation non vierge exige une enveloppe de validité explicite (conditions, hypothèses, *defeaters*). |
| **DC-4** | Gouvernance des jalons humains | **Exécution par jalons de validation ciblés (`H1` après Phases 1–2, `H2` après Phase 3)** | `RATIFIED` | Respecte l'obligation de soumettre les fondations conceptuelles/méthodologiques puis les constats majeurs sur POCOMA à discussion humaine avant de figer le navigateur expérimental et le bilan d'industrialisation. |
| **DC-5** | Régime d'observation de POCOMA | **Analyse 100 % statique et documentaire en lecture seule stricte** | `RATIFIED` | Garantit une non-altération absolue du dépôt `/Users/julien.guezennec/Dev/projects/pocoma` (figé sur `f52ac322e1cb28ccb6eadf6d0340508d9a597c4e`) en exploitant le code, le SQL, les tests et les dossiers de certification L1–L7.5. |
| **DC-6** | Logique de conjonction SRM v1.1 (Jalon H1) | **Conserver les 4 niveaux sans empilement linéaire forcé + 3 opérateurs formels de conjonction** | `RATIFIED` | (1) `Capability` = action fonctionnelle/domaine, tandis que `DesignConstruct` (mécanisme) peut soutenir directement une `Guarantee` ; (2) `uncoveredResidual` sur `Responsibility` + `violationCondition` sur `Guarantee` ; (3) `causalRole` (`CONSTITUTIVE_NECESSARY` \| `ACCELERATING_OPTIMIZATION` \| `DEFENSIVE_REDUNDANT`) sur les liens de satisfaction + ciblage des preuves (`testedMechanismIds`, `residualGapVsEnvelope`). |
| **DC-7** | Micro-itération SRM v1.2 (Jalon H2 — Option A) | **Ajouter `OBSERVED_EXECUTABLE`, `anchorRole` (L6), `workingTreeState` et `CausalScenario`** | `RATIFIED` | Corrige les 4 frictions empiriques identifiées sur POCOMA (252 nœuds) avant le navigateur Phase 4 : séparation promesse documentaire (`DECLARED`) vs fait matériel exécutable (`OBSERVED_EXECUTABLE`), hiérarchisation signal/bruit en `L6` (`CAUSAL_ANCHOR` vs `STRUCTURAL_CONTAINER`), traçabilité de l'overlay non commis `S1-00` et navigabilité des parcours causaux inter-projections. |
| **DC-8** | Exposition aux agents IA via MCP (V1) | **Serveur MCP Node.js (`@modelcontextprotocol/sdk`, transport `stdio`), lecture seule + anti-staleness Git, moteur mutualisé avec `prototype/src/graphEngine.js` + évaluation A/B** | `RATIFIED` | Garantit l'identité sémantique exacte entre l'interface humaine (Phase 4) et les agents IA, protège contre les réponses périmées via comparaison de l'empreinte Git du dépôt cible, et valide empiriquement l'apport du MCP sur 3 scénarios POCOMA. |

---

## 2. Hypothèses de travail adoptées par défaut (Plan Directeur — 2026-12-31)

| ID | Hypothèse documentée | Portée | Condition de révision |
| :--- | :--- | :--- | :--- |
| **H-1** | Révision de référence POCOMA figée sur l'état exact du disque local (`HEAD = f52ac322e1cb28ccb6eadf6d0340508d9a597c4e` + modifications locales préexistantes du 2026-12-01 autour de `S1-00_Global_Intent_Uniqueness_Report.md`, empreinte SHA-256 `d207d92e...70f9`). Les documents `docs/archive/` (V2) sont traités comme archives historiques non normatives sauf dépendance active dans le code V3. | Phase 3 | Si l'utilisateur demande d'étudier `HEAD` pur via `git show` en ignorant le working tree local. |
| **H-2** | Rédaction analytique et interfaces humaines en **français** ; identifiants de schéma, prédicats relationnels et code outillé en **anglais**. | Toutes phases | Demande explicite contraire. |
| **H-3** | Format pivot de connaissance en **JSON canonique** validé par **JSON Schema (Draft 2020-12)** + validateur sémantique Python 3 (`validate_model.py`). | Phases 1–4 | Découverte d'une expressivité insuffisante lors de l'encodage complet de POCOMA. |
| **H-4** | Artefacts interactifs (Phases 1 et 4) réalisés en web standard autonome sans backend propriétaire, le navigateur Phase 4 chargeant dynamiquement tout fichier JSON conforme au schéma SRM v1. | Phases 1 & 4 | Aucune. |
| **H-5** | Loi de granularité adaptative L6 : couverture exhaustive des 43 modules Maven et 10 conteneurs T1A, et descente au grain classe / méthode / table SQL / test sur les chaînes porteuses de garanties (maximale sur *fidélité comptable*, *traitements asynchrones* et *identité/binding*). | Phase 3 | Si un composant périphérique s'avère affecter une garantie critique. |
| **H-6** | Isolation épistémique effective des analyses descendante, ascendante et probatoire via des sous-agents à contextes séparés et périmètres de lecture filtrés. | Phases 2 & 3 | Aucune. |

---

## 3. Questions ouvertes suivies

- **QO-1 (Résolue en Phase 1 via DC-1)** : *Les niveaux L0–L6 constituent-ils une hiérarchie, des perspectives complémentaires ou une combinaison des deux ?* → Résolue par la structure de **graphe stratifié à perspectives téléologique, représentationnelle, mécaniste et probatoire avec boucles d'émergence Twin Peaks** (voir `model/01-critical-analysis-and-state-of-the-art.md` et `model/02-metamodel-specification.md`).
- **QO-2 (À instruire en Phase 3)** : *La responsabilité « Fournir des propositions de remboursement conformes aux positions calculées » mentionnée dans `context/pocoma-case-study.md` est-elle implémentée dans POCOMA V3, différée ou hors périmètre de l'API `/api/v3` actuelle ?*
- **QO-3 (À instruire en Phase 3)** : *Quel est le contrat exact de cohérence inter-projections lorsqu'un client observe un `CommandResult` terminé via `critical-read-worker` avant que `pot-read-worker` n'ait matérialisé `PotBalance` et `PotVersion` ?*
