# Évaluation Critique de la Sortie Phase 3 au Regard de l'Ambition — Faut-il Itérer sur le Métamodèle ?

Date : `2026-12-31`
Objet évalué : [pocoma-solution-model.json](model/pocoma-solution-model.json) (`252` nœuds, `535` relations) et [04-confrontation-and-deep-dives.md](04-confrontation-and-deep-dives.md)
Référentiel d'ambition : [context/vision.md](../../context/vision.md) et [.agents/rules/analysis-principles.md](../../.agents/rules/analysis-principles.md)

---

## 1. Le test de vérité : la Phase 3 a-t-elle produit une maîtrise inaccessible par une documentation ou une revue de code ordinaire ?

POCOMA constitue un banc d'essai particulièrement exigeant : contrairement à la moyenne des projets industriels, il possède déjà **10 spécifications normatives (`SPEC-01..10`)**, des dossiers de clôture rigoureux (`L7.5`), **1 222 tests Maven passants à 100 %**, **52 tests d'architecture ArchUnit** et un registre explicite de dettes techniques. Si notre démarche n'était qu'un générateur de documentation intelligent, elle n'aurait fait que résumer proprement cette documentation déjà excellente.

Or la confrontation à triple aveugle outillée par **SRM v1.1** a fait émerger **quatre catégories de connaissances critiques** qu'aucun des documents de POCOMA ne rendait visibles :

### 1.1 Mise au jour de défauts d'interaction entre sous-systèmes individuellement « conformes »
- **Le paradoxe du `404` post-`CommandResult(CHANGED, V)` (`CE-01`)** : pris séparément, `critical-read-worker` est conforme, `pot-read-worker` est conforme et `ReadPot.java:48,71-74` protège correctement l'opacité anti-oracle. C'est uniquement en confrontant la *chaîne de représentation* et la *promesse de fraîcheur* que surgit la faille : un créateur de Pot ou un participant venant d'accepter une invitation, après avoir reçu `CommandResult = CHANGED` à la version $V$, reçoit **`HTTP 404 Not Found`** (et non `503`) en interrogeant son Pot avec `minVersion=V` pendant la fenêtre asynchrone — tandis que la documentation utilisateur (`guides/queries.md:19`, `reference/api.md:37`) contredit dans l'autre sens `SPEC-04 §10` pour les membres déjà rattachés, et que le catalogue SQL `V5__projection_availability.sql` tourne à vide vis-à-vis de `http-read` faute de privilège `SELECT`.

### 1.2 Déconstruction falsificationniste du « 100 % de tests verts » (`INV-CONJ-4`)
- Sans l'obligation imposée par SRM v1.1 de relier chaque `Evidence` à un `testedMechanismIds` précis et d'énoncer `falsifiedProperty` + `harnessAssumptions`, un auditeur humain ou IA voit `AdmissionWakeupIsolationTest: PASS` et `ReadQuotaPostgresTest: PASS` et coche les garanties correspondantes.
- L'audit probatoire a démontré que :
  1. `AdmissionWakeupIsolationTest.java:41-52` est **tautologique** (il teste un `try/catch` écrit dans une lambda locale du test sans jamais appeler `AdmissionHttpConfiguration`) ;
  2. l'absence d'`OutOfMemoryError` sous `-Xmx512m` n'est prouvée en intégration PostgreSQL qu'à **`Q=2`**, alors que la topologie déployée configure **`Q=8`** (`docker/v3-five-runtimes/http-read.properties:22-25`) ;
  3. les tests de reprise de bail écrasent les durées à `1,5 s`, occultant le gel opérationnel réel de **~238,5 s** en cas de perte d'un worker.

### 1.3 Mesure exacte de la frontière entre garantie mathématique et contrat social (`INV-CONJ-1`)
- L'attribut `uncoveredResidual` sur les 7 responsabilités a empêché l'amalgame classique entre *exactitude du calcul* et *fidélité au monde*. Le modèle établit simultanément la très haute solidité algébrique interne (`Fraction(BigInteger)` irréductible, triple garde de somme nulle, incrémentalité `N-M` vérifiée par oracle) **et** la frontière exacte de ce que le logiciel abandonne hors de son périmètre : absence totale de propositions de remboursement et d'arrondi au centime, rétroactivité silencieuse d'un changement de `defaultWeight` sur le passé actif non pondéré, pouvoir d'édition/suppression unilatérale des dépenses d'autrui, et devise unique implicite.

### 1.4 Séparation opérationnelle entre organes vitaux et optimisations volatiles (`INV-CONJ-3`)
- La distinction `CONSTITUTIVE_NECESSARY` (verrou ligne `FOR UPDATE` + `clock_timestamp()` post-attente dans `JdbcConsumptionSlotStore.protectFinal`, polling SQL permanent) vs `ACCELERATING_OPTIMIZATION` (indices volatils Core NATS 0-octet) rend immédiatement calculable la différence entre une modification qui menace l'intégrité/complétude et une modification qui n'affecte que la latence au repos.

---

## 2. Retour d'expérience sur la question posée au Jalon H1 : les 4 niveaux tenaient-ils la route ?

L'expérimentation grandeur nature sur POCOMA valide empiriquement l'arbitrage **DC-6** pris au Jalon H1 :

| Articulation testée | Verdict empirique sur POCOMA | Preuve concrète dans le modèle obtenu |
| :--- | :--- | :--- |
| **`Responsibility` vs `Guarantee`** | **Indispensable (à conserver absolument)** | `7` responsabilités contre `20` garanties. Les `uncoveredResidual` des 7 responsabilités résument en quelques lignes les limites socio-techniques majeures de POCOMA qu'aucune garantie isolée ne montre. |
| **Découplage non linéaire `Capability` vs `DesignConstruct`** | **Succès net (zéro paraphrase)** | `15` capacités (vraies actions domaine/frontière, dont `CAP-compute-reimbursement-proposals` identifiée comme absente) et `11` constructions de conception (`DSN-*` reliées directement aux garanties techniques sans fausses capacités miroirs). |
| **Opérateurs de conjonction SRM v1.1 (`INV-CONJ-1..4`)** | **Levier principal de nouveauté** | Ce sont eux — bien plus que la taxonomie des strates — qui ont forcé les agents à découvrir les *defeaters*, l'oracle `409` de `S1-00` et les tests sous-dimensionnés. |

---

## 3. Critique sans complaisance : les 4 limites et frictions de SRM v1.1 observées en Phase 3

Malgré ces résultats probants, l'encodage réel d'un système de 43 modules fait apparaître **quatre défauts structurels dans SRM v1.1** qu'il faut regarder en face avant de construire le navigateur expérimental (Phase 4) :

### Friction F1 (Majeure) — Absence des *Parcours Causaux Multi-Étapes* (`InteractionFlow` / `CausalScenario`)
- **Constat** : SRM v1.1 représente parfaitement les chaînes *verticales* (`Monde ↔ Responsabilité ↔ Garantie ↔ Mécanisme ↔ Code ↔ Preuve`) et la dérivation d'*une* représentation (`WRITE → READ`). Mais il ne possède **aucun concept pour représenter une séquence temporelle traversant plusieurs représentations du point de vue d'un acteur** (ex. `POST /commands (CreatePot)` → lecture de `CommandResult=CHANGED@V` sur `critical-read` → `GET /pots/{id}?minVersion=V` sur `pot-read` → `404` inattendu ; ou `POST Unlink` → lecture résiduelle de `GET /invitations/by-creation-request/{id}`).
- **Impact sur l'ambition** : dans un système asynchrone ou distribué, une grande partie de l'incompréhension humaine porte sur l'*ordre temporel et causal entre plusieurs actions/lectures*. Sans objet de parcours traversant le graphe, le futur navigateur (Phase 4) montrera d'excellentes coupes statiques, mais peinera à faire comprendre la dynamique d'une course inter-projections.

### Friction F2 (Épistémique) — Surcharge sémantique du statut `DECLARED` entre *Parole Normative* et *Constat Matériel du Code*
- **Constat** : dans `pocoma-solution-model.json`, `192` nœuds sur `252` portent `epistemicStatus: "DECLARED"`, car `pom.xml`, les tables SQL et les classes Java « déclarent » leur structure au même titre que `SPEC-04` « déclare » une exigence.
- **Impact sur l'ambition** : cela écrase une distinction cardinale de [.agents/rules/analysis-principles.md](../../.agents/rules/analysis-principles.md) : **une promesse écrite dans un document (`DECLARED` / normatif)** n'a pas le même statut épistémique qu'**un artefact exécutable matériellement présent dans le code (`OBSERVED` / matériel)** ou qu'**un invariant déduit de son exécution (`INFERRED`)**. Dans le navigateur Phase 4, un humain voudra distinguer au premier coup d'œil *ce qui est promis dans la spec* de *ce qui existe physiquement dans le code*.

### Friction F3 (Cognitive / Signal-sur-Bruit) — Poids visuel de l'inventaire modulaire `L6` (`91` nœuds sur `252`)
- **Constat** : pour garantir une couverture exhaustive des 43 modules Maven et des 10 conteneurs (`P3-CA3`), la strate `L6_IMPLEMENTATION` compte `91` nœuds (36 % du modèle). Or ~55 de ces nœuds sont des enveloppes structurelles (`IMP-MOD-*`, `IMP-FAM-*`), tandis qu'environ ~25 nœuds (`IMP-CLS-*`, `IMP-SQL-*`) sont les **ancres causales critiques** où résident effectivement les invariants et les failles (`Fraction`, `ReadPot`, `JdbcConsumptionSlotStore`, `HmacAdmissionProtection`).
- **Impact sur la Phase 4** : si le navigateur traite toutes les `ImplementationUnit` à égalité sans attribut `anchorRole` (`CAUSAL_ANCHOR` vs `STRUCTURAL_CONTAINER`), l'exploration visuelle d'une garantie sera encombrée par la plomberie modulaire Maven au détriment des classes/requêtes SQL décisives.

### Friction F4 (Gouvernance Git réelle) — Superposition `Commit HEAD` vs `Working-Tree Overlay non commis`
- **Constat** : POCOMA présentait un chantier local non commis (`S1-00`, 22 fichiers modifiés) qui change les garanties d'admission, crée une contradiction avec `guides/commands.md` et casse `test_verification.py`. Dans SRM v1.1, cette nuance n'est portée que globalement dans `metadata` et dans des notes textuelles, et non par un marqueur structuré `workingTreeState` (`COMMITTED_HEAD` | `UNCOMMITTED_OVERLAY`) sur les assertions concernées.

---

## 4. Recommandation d'arbitrage avant de lancer la Phase 4 (Navigateur Expérimental)

Le métamodèle **n'a pas besoin d'être refondu** : son cœur (les 4 niveaux non linéaires + `InformationRepresentation` + les 4 invariants de conjonction `INV-CONJ-1..4`) a prouvé sa fécondité sur un cas réel complexe. En revanche, **une itération légère et ciblée (`SRM v1.1 → v1.2`)** avant de coder le navigateur Phase 4 démultipliera l'intelligibilité du prototype :

1. **Option A (Recommandée — Micro-itération SRM v1.2 puis Phase 4)** :
   - Ajouter **`OBSERVED_EXECUTABLE`** dans `epistemicStatus` (réservant `DECLARED` aux intentions/spécifications documentaires et `OBSERVED_EXECUTABLE` aux faits matériels constatés dans le code/SQL/config, `INFERRED` restant pour les propriétés analytiquement déduites) + marqueur optionnel `dirtyOverlay: true` sur les provenances touchées par `S1-00` (**corrige F2 et F4**) ;
   - Ajouter **`anchorRole: "CAUSAL_ANCHOR" | "STRUCTURAL_CONTAINER"`** sur `ImplementationUnit` pour hiérarchiser le rapport signal/bruit (**corrige F3**) ;
   - Ajouter une liste de **`scenarios` (`CausalScenario` — 4 parcours multi-étapes ordonnés sur POCOMA : cycle nominal d'une dépense, paradoxe `404` post-`CHANGED`, cycle `Unlink` et accès résiduels, bascule `NATS CONNECTED → DEGRADED` et reprise de bail)** référençant les nœuds existants (**corrige F1** et offrira au navigateur Phase 4 un mode « Parcours temporels & courses asynchrones » exceptionnel !).
   - *Coût* : ~15 minutes de mise à jour automatisée via `compile_confronted_model.py` + `validate_model.py`, zéro ré-extraction nécessaire.

2. **Option B (Passage immédiat en Phase 4 sur SRM v1.1 gelé)** :
   - Construire immédiatement le navigateur expérimental sur `pocoma-solution-model.json` v1.1 actuel (`252` nœuds, `535` relations) et verser les constats `F1` à `F4` au rapport d'évaluation finale de la Phase 5 comme spécification de SRM v2.
