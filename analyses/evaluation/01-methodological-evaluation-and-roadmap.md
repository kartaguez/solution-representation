# Phase 5 — Évaluation Critique du Dispositif et Trajectoire d'Industrialisation

Date : `2027-01-01`
Base empirique : Conception de **SRM v1.0 → v1.1 → v1.2**, expérimentation complète sur **POCOMA** (`f52ac322` + overlay local `S1-00`, `252` nœuds, `535` relations, `4` parcours causaux) et navigateur expérimental (`prototype/`).

---

## 1. Évaluation empirique du modèle et de la méthodologie à l'épreuve des difficultés réelles

L'expérimentation sur POCOMA — un système transactionnel CQRS distribué de 43 modules Maven déjà remarquablement documenté et testé — a constitué un révélateur idéal. Elle a mis en évidence à la fois la **fécondité réelle** de la démarche et **quatre difficultés concrètes** ayant déjà motivé deux itérations du métamodèle en cours de projet :

### 1.1 Ce que les frictions rencontrées ont appris et corrigé

| Difficulté rencontrée sur le terrain | Cause racine identifiée | Réponse apportée (SRM v1.1 / v1.2 & Méthodologie) |
| :--- | :--- | :--- |
| **1. Risque de « graphe de traçabilité plat » à la fin de la Phase 1** | Des arêtes binaires génériques (`requires`, `contributesTo`, `verifies`) ne distinguaient ni le résidu non couvert d'une responsabilité, ni un organe vital d'une optimisation volatile, ni le maillon précis testé par une preuve. | **SRM v1.1 (`DC-6`)** : 4 invariants de conjonction (`INV-CONJ-1..4`) imposant `uncoveredResidual`, `violationCondition`, `causalRole` (`CONSTITUTIVE_NECESSARY` vs `ACCELERATING_OPTIMIZATION` vs `DEFENSIVE_REDUNDANT`) et `testedMechanismIds`. |
| **2. Pollution de l'analyse ascendante par `app/**/target/**`** | Les répertoires compilés locaux contenaient encore 31 migrations SQL de l'ancienne architecture V2 (`V1..V31`), capables d'induire de fausses contradictions avec le code V3 actif. | **Agent 00 (`Source Cartographer`)** : exclusion formelle des répertoires de build et classification stricte en 6 rangs d'autorité `T0..T5` avant tout lancement d'agent d'analyse. |
| **3. Saturation de quota (`HTTP 429`) sous parallélisme massif** | L'exécution simultanée de 3 sous-agents d'exploration lourds (~940k tokens cumulés) a déclenché un rejet de quota concurrent. | **Persistance sur disque + reprise séquentielle** : chaque agent conservant son contexte isolé (`H-6`), la reprise séquentielle 1-à-1 a permis d'achever les 3 extractions sans perte ni contamination croisée. |
| **4. Quatre frictions structurelles sur le graphe consolidé de 252 nœuds** | (a) Surcharge de `DECLARED` entre promesse de spec et fait matériel du code ; (b) poids visuel des 43 modules Maven noyant les 25 ancres causales critiques ; (c) absence de parcours temporels inter-projections (`CE-01`) ; (d) présence d'un overlay Git non commis (`S1-00`). | **SRM v1.2 (`DC-7`)** : ajout de `OBSERVED_EXECUTABLE`, `anchorRole` (`CAUSAL_ANCHOR` vs `STRUCTURAL_CONTAINER`), `workingTreeState` (`COMMITTED_HEAD` vs `UNCOMMITTED_OVERLAY`) et `CausalScenario` (`SCN-*`). |

### 1.2 Pertinence de la brigade à triple aveugle

Le choix méthodologique le plus rentable de toute l'expérimentation est sans conteste le **pare-feu épistémique initial entre Agent 01 (`T0+T3`), Agent 02 (`T1`) et Agent 03 (`T2+T4`)** :
- Sans ce cloisonnement, un analyste unique lisant `README.md` (« baux de 30 s, fencing strict, 1 222/1 222 tests PASS ») aurait naturellement validé la plupart des promesses.
- Le croisement en aveugle a fait surgir de manière reproductible des constats profonds : la triple contradiction `404`/`503` autour de `ReadPot.java:48,71-74` et de `V5__projection_availability.sql`, le test unitaire tautologique `AdmissionWakeupIsolationTest.java:41-52`, l'écart `Q=2` testé vs `Q=8` déployé sous `-Xmx512m`, la rétroactivité silencieuse de `defaultWeight`, l'absence complète de moteur de propositions de remboursement et l'oracle inter-utilisateurs `409` introduit par le chantier local `S1-00`.

---

## 2. Frontière épistémique : ce que le dispositif établit vs ce qu'il ne permet PAS d'établir

Conformément à la rigueur épistémique exigée, une méthode scientifique se définit autant par ce qu'elle **exclut de son pouvoir de preuve** que par ce qu'elle révèle.

### 2.1 Ce que le dispositif permet réellement de comprendre et de vérifier

1. **La téléologie complète d'un composant (`Code → Pourquoi`)** : comprendre instantanément quelles finalités, responsabilités, représentations et garanties dépendent d'une classe, d'une table SQL ou d'un worker, et avec quel **rôle causal** (constitutif vs accélérateur).
2. **La frontière entre ce que le logiciel garantit et ce qu'il délègue au monde humain** : mesurer explicitement les résidus déontiques (`uncoveredResidual`) et les hypothèses sociales ou opérationnelles implicites (`Assumption`).
3. **La cohérence inter-sources et inter-couches** : détecter systématiquement les contradictions entre spécifications normatives, guides utilisateurs, registres de dettes, code exécutable et suites de tests.
4. **La portée réelle des preuves existantes** : distinguer un test passant qui falsifie véritablement un invariant transactionnel d'un test tautologique, d'un mock ou d'un banc sous-dimensionné par rapport à la configuration déployée (`Q=2` vs `Q=8`, bail `1,5 s` vs `240 s`).
5. **Le rayon d'impact différencié avant modification (*Blast Radius*)** : anticiper, avant d'écrire une ligne de code, si une modification menace une garantie de sûreté/intégrité (`CONSTITUTIVE_NECESSARY`) ou uniquement une optimisation de latence (`ACCELERATING_OPTIMIZATION`).
6. **L'ancrage physique vérifiable** : `validate_model.py --verify-source-paths` garantit mathématiquement qu'aucun fichier ni plage de lignes citée dans le modèle n'est hallucinée.

### 2.2 Ce que le dispositif NE permet PAS d'établir (Limites intrinsèques)

1. **Absence de preuve formelle exhaustive d'absence de défauts** : une analyse statique conduite par des agents IA, même contradictoire, explore des vecteurs d'attaque plausibles mais ne réalise pas une exploration exhaustive d'espace d'états. Elle ne remplace ni un *model checker* (TLA+, Alloy) pour prouver l'absence de deadlock distribué, ni des tests mutationnels pour certifier l'exhaustivité d'une suite de tests.
2. **Vérité ontologique hors du système informatique** : la représentation rend visible l'écart entre paiement réel et dépense déclarée, mais ne peut évidemment pas vérifier la véracité des actes humains externes.
3. **Propriétés émergentes de performance et de résilience sous charge réelle (L8)** : les comportements de saturation CPU/RAM, de fragmentation de tas JVM, de latence disque, de bascule PostgreSQL HA ou de partition réseau sur un cluster NATS 3 nœuds ne peuvent être établis que par expérimentation dynamique sur l'infrastructure cible.
4. **Équivalence sémantique complète de requêtes SQL arbitraires** : au-delà de l'inspection des contraintes et des tests d'équivalence existants, le dispositif ne prouve pas formellement l'équivalence relationnelle de toutes les requêtes complexes sur toute distribution de données.
5. **Immunité contre l'obsolescence hors cycle Git/CI** : la représentation est valide pour l'empreinte Git mesurée (`f52ac322` + overlay `S1-00`). Sans automatisation incrémentale à chaque *pull request*, elle divergerait progressivement du code.
6. **Garantie d'absence de faux négatifs humains/IA** : un invariant implicite ou un bogue subtil enfoui dans une branche rare peut échapper aux agents s'il ne croise ni les axes d'approfondissement ni les heuristiques de l'Agent 05.

---

## 3. Propositions d'améliorations (vers SRM v2) et Trajectoire d'Industrialisation

Pour passer d'une expérimentation scientifique probante à un outil d'ingénierie exploitable au quotidien par des équipes humaines **et** par des agents de développement IA, trois chantiers progressifs sont recommandés :

### Horizon 1 — Automatisation hybride et portes CI de « dérive épistémique » (Court terme)

1. **Extraction structurelle déterministe de `L6_IMPLEMENTATION` et `T2` (Zéro LLM pour l'inventaire)** :
   - Remplacer l'extraction par LLM des 43 modules Maven, schémas SQL et inventaires de tests par un extracteur statique déterministe (parsing `pom.xml`, AST Java / Tree-sitter, Flyway SQL, JUnit XML).
   - *Gain* : réduction estimée de **60 à 70 % du coût en jetons** et élimination de tout risque d'oubli structurel, en réservant le raisonnement IA aux strates à forte valeur sémantique (`L0..L5`, confrontations, contre-exemples et enveloppes de validité).
2. **Mise à jour incrémentale pilotée par `git diff` et portes CI (*Epistemic Drift Gates*)** :
   - À chaque commit ou PR modifiant un ensemble de fichiers $\Delta F$, un outil CI interroge les `ProvenanceRef.path` du modèle SRM :
     - identifie les `CAUSAL_ANCHOR` touchés et calcule leur *Blast Radius* ascendant ;
     - vérifie si des garanties `CONSTITUTIVE_NECESSARY` sont impactées et indique **quelles tranches de vérification canoniques** (en synergie directe avec [Reactor_Verification_Policy.md](../../../pocoma/docs/testing/Reactor_Verification_Policy.md) !) doivent être rejouées ;
     - alerte automatiquement si un guide utilisateur ou une spécification liée par `contradicts` ou `represents` n'a pas été révisé en cohérence.

### Horizon 2 — Exposition aux agents IA via un serveur MCP (`solution-representation-mcp`) (Moyen terme)

Conformément à l'ambition formulée dans [vision.md](../../context/vision.md) (*« À terme, cette représentation devra également être exploitable par des agents IA, notamment au travers d'interfaces MCP »*), le format JSON indépendant de l'UI est déjà prêt pour alimenter un serveur **MCP** en lecture/interrogation exposant six primitives déterministes à tout agent de codage avant qu'il ne touche au code :

| Outil MCP proposé | Entrée | Réponse structurée fournie à l'agent de codage |
| :--- | :--- | :--- |
| `srm_why_exists` | `node_id` ou `file_path` | Chaîne téléologique ascendante (`L6 → L2 → L1 → L0`) + `uncoveredResidual` des responsabilités servies. |
| `srm_blast_radius` | `node_id` ou `file_path` | Garanties menacées classées en `CONSTITUTIVE_NECESSARY` vs `ACCELERATING_OPTIMIZATION` + représentations impactées. |
| `srm_guarantee_contract` | `guarantee_id` | `violationCondition`, `validityEnvelope`, `residualDefeaters`, preuves liées et hypothèses de harnais. |
| `srm_epistemic_radar` | `severity_min` | Liste priorisée des contradictions actives, zones `UNKNOWN`, angles morts de preuve et assertions d'overlay non commis. |
| `srm_trace_scenario` | `scenario_id` | Étapes ordonnées d'un parcours causal multi-projections et points d'anomalie à ne pas régresser. |
| `srm_check_diff_impact` | `changed_paths[]` | Carte des assertions devenues `STALE`, preuves à relancer et alertes de dérive documentaire sur une PR. |

### Horizon 3 — Évolutions conceptuelles vers SRM v2 (Long terme)

1. **Typage formel des transitions d'état et couplage aux méthodes formelles légères** : permettre d'attacher à une `Guarantee` critique ou à un `CausalScenario` un prédicat exécutable (spécification TLA+, propriété `jqwik` / *property-based test*, ou requête SQL d'invariant) pour passer d'un texte `violationCondition` à une vérification semi-formelle continue.
2. **Métamodèle de gouvernance des conflits et décisions de fermeture** : ajouter un cycle de vie sur les `EpistemicFinding` (`OPEN` → `ACCEPTED_AS_RESIDUAL_RISK` | `FIXED_IN_COMMIT` | `DEFERRED_TO_MILESTONE`) afin que la représentation devienne un véritable **tableau de bord vivant de maîtrise des risques** plutôt qu'un audit ponctuel.
3. **Fédération multi-solutions** : relier plusieurs graphes SRM (ex. POCOMA + Keycloak + client mobile/BFF) par des arêtes inter-systèmes sur les `InformationRepresentation` échangées aux frontières, permettant de vérifier bout-en-bout les hypothèses *Rely-Guarantee* entre équipes.
