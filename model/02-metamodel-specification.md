# Spécification Normative du Métamodèle Générique — SRM v1.2 (*Solution Representation Metamodel*)

Version : `1.2.0`
Schéma formel associé : [solution-representation.schema.json](schema/solution-representation.schema.json)

---

## 1. Principes d'architecture du métamodèle

Le métamodèle **SRM v1** est conçu pour représenter n'importe quelle solution informatique — transactionnelle, événementielle, analytique, embarquée ou distribuée — sans dépendre du domaine de POCOMA ni d'une technologie particulière.

Il repose sur cinq invariants de construction :

1. **Topologie en hypergraphe orienté stratifié (DC-1)** : chaque concept appartient à l'une des **7 strates téléologiques (`L0_WORLD` à `L6_IMPLEMENTATION`)** ou à l'espace **transversal (`TRANSVERSE`)**. Les décompositions internes à une même strate (`decomposesInto`) forment un graphe acyclique orienté (DAG), tandis que les relations inter-strates forment un graphe général autorisant la mutualisation plusieurs-à-plusieurs et les boucles d'émergence architecturale (*Twin Peaks*).
2. **Citoyenneté de premier rang des représentations et de l'autorité (DC-2)** : les données ne sont pas réduites à des structures de stockage ; elles sont modélisées comme des `InformationRepresentation` qualifiées par leur stade sémiotique (`ACQUISITION_ACT`, `AUTHORITATIVE_STATE`, `DERIVED_PROJECTION`), leur régime d'autorité et leurs exigences de fidélité vis-à-vis du référent du monde.
3. **Orthogonalité Ontologie × Épistémologie × Assurance (DC-3)** :
   - *Ontologie* : `stratum` + `kind` disent **ce qu'est** l'élément ;
   - *Épistémologie* : `epistemicStatus` + `provenance` disent **comment et avec quelle certitude nous savons** ce qui est affirmé ;
   - *Assurance* : `satisfactionPosture` + `validityEnvelope` disent **dans quelle mesure et sous quelles conditions** une garantie ou responsabilité est effectivement étayée par des preuves.
4. **Monde ouvert à lacunes réifiées** : l'absence de connaissance (`UNKNOWN`), les contradictions (`CONTRADICTED`) et les anomalies d'alignement (`EpistemicFinding`) sont des nœuds et relations explicites du modèle, interrogeables au même titre que les composants logiciels.
5. **Indépendance totale vis-à-vis de l'interface utilisateur** : aucun attribut visuel (coordonnées, couleurs, mise en page) n'appartient au métamodèle canonique.

---

## 2. Taxonomie des Strates et Types d'Entités (`Node`)

Chaque nœud du graphe possède un couple cohérent `(stratum, kind)` défini dans la table normative ci-dessous.

| Strate (`stratum`) | Type (`kind`) | Préfixe ID | Responsabilité sémantique et attributs spécifiques |
| :--- | :--- | :--- | :--- |
| **`L0_WORLD`** | `WorldActor` | `WLD-ACT-` | Personne, collectif, organisation, rôle social ou système tiers préexistant hors du contrôle de la solution. |
| **`L0_WORLD`** | `WorldArtifactOrPhenomenon` | `WLD-PHN-` | Objet concret, événement réel, flux économique ou fait social du monde extérieur (ex. avance d'argent réelle). |
| **`L0_WORLD`** | `WorldConvention` | `WLD-CNV-` | Règle sociale, contrat, norme métier ou loi mathématique/juridique gouvernant le domaine indépendamment du logiciel. |
| **`L1_PURPOSE`** | `Purpose` | `PUR-` | Raison d'être, besoin humain, problème visé ou valeur attendue justifiant l'intervention du système dans le monde. |
| **`L2_RESPONSIBILITY`** | `Responsibility` | `RSP-` | Engagement dont le système doit rendre compte auprès des acteurs du monde (conservation, calcul, contrôle d'accès, exposition). Porte une `satisfactionPosture` et, dès qu'évaluée, un `uncoveredResidual` explicitant ce que la conjonction des garanties laisse hors couverture. |
| **`L2_RESPONSIBILITY`** | `InformationRepresentation` | `REP-` | Représentation confiée au système ou produite par lui. Attributs obligatoires : `representationStage` (`ACQUISITION_ACT` \| `AUTHORITATIVE_STATE` \| `DERIVED_PROJECTION`), `authorityPolicy` et `fidelityObligations`. |
| **`L3_GUARANTEE`** | `Guarantee` | `GRT-` | Propriété attendue et falsifiable. Attributs obligatoires : `guaranteeCategory`, `guaranteeOrigin` (`DOMAIN_PRIMARY` \| `ARCHITECTURAL_DERIVED`), `modality` (`ABSOLUTE_IN_SCOPE` \| `CONDITIONAL` \| `BEST_EFFORT`), `violationCondition` (si non `UNKNOWN`), `satisfactionPosture` et `validityEnvelope` (si évaluée). Peut référencer `subjectIds` (`REP-*`/`CAP-*`). |
| **`L4_CAPABILITY`** | `Capability` | `CAP-` | Pouvoir d'action fonctionnel ou opérationnel offert à la frontière du système ou du domaine (transformer ou exposer une représentation), décomposable et mutualisable. **Règle non linéaire (DC-6)** : ne jamais créer de fausse `Capability` paraphrasant un pur mécanisme technique interne (`L5_DESIGN`). |
| **`L5_DESIGN`** | `DesignConstruct` | `DSN-` | Mécanisme architectural, composant logique, contrat/protocole, structure de données ou algorithme de synchronisation/concurrence. Peut réaliser une `Capability` **ou** soutenir directement une `Guarantee` / atténuer une `ThreatOrFailureMode`. |
| **`L5_DESIGN`** | `DesignDecision` | `ADR-` | Décision structurante de conception précisant `rationale`, `alternativesConsidered` et `consequences` (compromis acceptés, menaces et garanties dérivées induites). |
| **`L6_IMPLEMENTATION`** | `ImplementationUnit` | `IMP-` | Réalisation matérielle dans le dépôt : `unitType` (`MODULE`, `RUNTIME_CONTAINER`, `PACKAGE`, `CLASS_OR_TYPE`, `FUNCTION_OR_METHOD`, `SQL_SCHEMA_OR_TABLE`, `SQL_CONSTRAINT_OR_INDEX`, `CONFIG_OR_TOPIC`, `SCRIPT_OR_CLI`). |
| **`TRANSVERSE`** | `Evidence` | `EVD-` | Élément probatoire vérifiable : `evidenceKind` (`UNIT_TEST`, `INTEGRATION_TEST`, `ARCHITECTURE_TEST`, `E2E_SCENARIO`, `TYPE_OR_SQL_CONSTRAINT`, `BENCHMARK_OR_QUALIFICATION_DOSSIER`, `RUNTIME_METRIC_OR_GUARD`), `falsifiedProperty`, `harnessAssumptions`, `testedMechanismIds` (maillons concrètement testés), `eliminatedThreatIds` et `residualGapVsEnvelope`. |
| **`TRANSVERSE`** | `Assumption` | `ASM-` | Condition supposée vraie (sur le monde, les acteurs, l'horloge, le réseau ou la base) pour qu'une garantie ou preuve tienne. Attribut `explicitness` : `EXPLICIT` \| `IMPLICIT`. |
| **`TRANSVERSE`** | `ThreatOrFailureMode` | `THR-` | Risque, panne, course critique, dette technique ou scénario adverse susceptible de mettre en défaut une garantie (*Defeater*). |
| **`TRANSVERSE`** | `EpistemicFinding` | `FND-` | Constat issu de la confrontation : lacune (`KNOWLEDGE_GAP_UNKNOWN`), contradiction (`ACTIVE_CONTRADICTION`), responsabilité sans garantie, garantie sans mécanisme, mécanisme orphelin, hypothèse implicite ou couverture probatoire insuffisante. |

---

## 3. Qualification Épistémique, Assurance et Provenance

### 3.1 Statut de connaissance (`epistemicStatus`) — Universel (Nœuds et Relations)

Tout nœud et toute relation porte obligatoirement l'une des cinq valeurs suivantes :

- `DECLARED` : explicitement déclaré dans une source documentaire normative ou un cadrage métier.
- `OBSERVED_EXECUTABLE` *(SRM v1.2)* : artefact matériel directement observé dans le code exécutable, le schéma SQL ou la configuration de déploiement (distinct d'une promesse documentaire).
- `INFERRED` : déduit analytiquement de l'inspection du code, d'un schéma SQL, d'une configuration ou de la composition de plusieurs sources.
- `HYPOTHETICAL` : hypothèse de travail ou propriété plausible formulée pour examen, non encore confirmée par les sources.
- `UNKNOWN` : information recherchée mais absente ou indécidable à partir des sources disponibles.
- `CONTRADICTED` : affirmation contredite par une autre source d'autorité supérieure ou égale, par le code effectif ou par un contre-exemple/test.

**Invariant de provenance (`INV-PROV-1`)** : tout élément dont le statut est `DECLARED`, `INFERRED` ou `CONTRADICTED` **doit** comporter au moins une entrée `ProvenanceRef` non vide pointant vers sa source exacte (`sourceKind`, `path`, `locator` ou justification déductive tracée).

### 3.2 Posture de satisfaction (`satisfactionPosture`) — Garanties et Responsabilités

Distincte de `epistemicStatus`, elle évalue si la propriété promise est réellement tenue :
*Exemple critique* : une garantie peut être `epistemicStatus: DECLARED` (elle est écrite noir sur blanc dans `SPEC-04`) tout en ayant `satisfactionPosture: PARTIALLY_SUPPORTED` ou `REFUTED` !

- `UNASSESSED` : aucune évaluation probatoire n'a encore été conduite.
- `PARTIALLY_SUPPORTED` : un mécanisme existe et certains tests ou contraintes l'étayent, mais des conditions limites, chemins asynchrones ou *defeaters* identifiés demeurent non couverts.
- `VERIFIED_IN_SCOPE` : des preuves falsifiables couvrent la propriété **à l'intérieur d'une enveloppe de validité explicite** (`validityEnvelope`), sans contre-exemple actif dans ce périmètre.
- `REFUTED` : l'implémentation ne réalise pas la propriété ou un contre-exemple démontre sa violation dans le périmètre annoncé.

**Invariant d'enveloppe (`INV-ASSUR-1`)** : aucune `Guarantee` ne peut recevoir la posture `VERIFIED_IN_SCOPE` ou `PARTIALLY_SUPPORTED` sans :
1. un objet `validityEnvelope` renseigné (`scope`, `preconditions`, `limits`), et
2. au moins une relation entrante `verifies` ou `supports` issue d'un nœud `Evidence`.

---

## 4. Sémantique Formelle des Relations (`Relation`)

Chaque relation est une assertion réifiée de premier rang possédant son propre `id` (`REL-...`), son `predicate`, son `source`, sa `target`, son `epistemicStatus`, un `causalRole` (obligatoire sur `guarantees` et optionnel sur `contributesTo`/`mitigates` : `CONSTITUTIVE_NECESSARY` \| `ACCELERATING_OPTIMIZATION` \| `DEFENSIVE_REDUNDANT`), une `rationale` optionnelle et sa `provenance`.

| Prédicat (`predicate`) | Signature typique (`source → target`) | Sémantique précise |
| :--- | :--- | :--- |
| `represents` | `InformationRepresentation \| DesignConstruct → World*` | Désigne le référent du monde extérieur dont la source maintient une image symbolique. |
| `derivesFromAuthority` | `InformationRepresentation → InformationRepresentation` | Relie une représentation dérivée (projection, vue) à la représentation amont qui fait foi sur son contenu. |
| `motivates` | `World* → Purpose` ; `Purpose → Responsibility` | Exprime la justification téléologique amont (*pourquoi* l'élément aval existe). |
| `assumesResponsibilityFor` | `Responsibility → Purpose \| World*` | Établit l'engagement pris par la solution vis-à-vis d'un besoin ou d'une convention du monde. |
| `stewards` | `Responsibility → InformationRepresentation` | Indique qu'une responsabilité gouverne l'acquisition, l'autorité, la fidélité ou la confidentialité d'une représentation. |
| `requires` | `Responsibility → Guarantee` ; `Capability → Capability` | Exprime une dépendance normative ou fonctionnelle nécessaire à l'accomplissement de la source. |
| `guarantees` | `Capability \| DesignConstruct → Guarantee` | Indique le moyen fonctionnel ou architectural qui revendique assurer une garantie. |
| `decomposesInto` | `X → X` *(même strate uniquement)* | Décomposition modulaire ou hiérarchique interne à une strate. **Contrainte stricte : graphe acyclique (DAG) par strate.** |
| `contributesTo` | `Capability → Responsibility \| Guarantee` ; `DesignConstruct → Capability` | Participation partielle (souvent conjointe avec d'autres nœuds) à la satisfaction de la cible. |
| `implements` | `ImplementationUnit → DesignConstruct \| Capability \| InformationRepresentation` | Ancrage concret d'un concept logique, d'une capacité ou d'une représentation dans un artefact du dépôt. |
| `dependsOn` | `ImplementationUnit \| DesignConstruct \| Capability → *` | Couplage technique, transactionnel ou opérationnel : une modification ou panne de la cible affecte la source. |
| `inducesGuarantee` | `DesignDecision \| DesignConstruct → Guarantee` | **Boucle Twin Peaks** : le choix architectural fait émerger une garantie technique dérivée (`ARCHITECTURAL_DERIVED`). |
| `constrainsGuarantee` | `DesignDecision \| DesignConstruct \| Assumption → Guarantee` | **Boucle Twin Peaks** : restreint le périmètre ou rend conditionnelle une garantie métier (ex. passage en fraîcheur éventuelle). |
| `introducesThreat` | `DesignDecision \| DesignConstruct → ThreatOrFailureMode` | Identifie un mode de défaillance créé par le choix d'architecture lui-même (ex. perte de bail de partition). |
| `mitigates` | `Capability \| DesignConstruct \| ImplementationUnit \| Guarantee → ThreatOrFailureMode` | Mécanisme ou propriété réduisant ou éliminant un mode de défaillance identifié. |
| `threatens` | `ThreatOrFailureMode → Guarantee \| Responsibility \| InformationRepresentation` | Qualifie le risque ou *defeater* pesant sur une propriété ou une représentation. |
| `conditions` | `Assumption → Guarantee \| Evidence \| DesignConstruct` | Énonce une hypothèse de validité (*Rely condition*) indispensable à la tenue de la cible. |
| `verifies` | `Evidence → Guarantee \| ImplementationUnit` | Atteste qu'une preuve soumet la cible à un test de réfutation direct dans son enveloppe de validité. |
| `supports` | `Evidence \| DesignDecision \| ImplementationUnit → *` | Apporte un étayage indirect ou structurel (ex. typage, revue, politique) sans constituer à lui seul une preuve complète. |
| `contradicts` | `* → *` | Signale une incompatibilité logique, sémantique ou comportementale constatée entre deux éléments. |
| `highlightsFinding` | `EpistemicFinding → *` | Rattache un constat d'anomalie épistémique à tous les nœuds concernés par l'écart. |

---

## 5. Couverture des 10 Questions Canoniques de Maîtrise

Le tableau suivant démontre que chacune des 10 questions formulées dans [vision.md](../context/vision.md) correspond à une requête algébrique déterministe sur un graphe SRM v1 :

| Question de maîtrise (`vision.md`) | Requête de parcours sur le graphe SRM v1 |
| :--- | :--- |
| **1. Dans quelle partie du monde cette solution intervient-elle ?** | Sélectionner `stratum == L0_WORLD` (`WorldActor`, `WorldArtifactOrPhenomenon`, `WorldConvention`) et leurs arêtes entrantes `represents` / sortantes `motivates`. |
| **2. Pourquoi existe-t-elle ?** | Sélectionner `kind == Purpose` (`L1_PURPOSE`), remonter `motivates` vers `L0_WORLD` et descendre `motivates` / `assumesResponsibilityFor` vers `L2_RESPONSIBILITY`. |
| **3. Quelles données et représentations lui confie-t-on ?** | Sélectionner `kind == InformationRepresentation`, ordonner les chaînes `derivesFromAuthority` (`DERIVED_PROJECTION → AUTHORITATIVE_STATE → ACQUISITION_ACT → represents → L0_WORLD`). |
| **4. Quelles responsabilités assume-t-elle ?** | Sélectionner `kind == Responsibility`, inspecter `stewards` (représentations) et `requires` (garanties associées, ou constater leur absence !). |
| **5. Quelles garanties apporte-t-elle ?** | Sélectionner `kind == Guarantee`, distinguer `DOMAIN_PRIMARY` vs `ARCHITECTURAL_DERIVED`, lire `modality`, `satisfactionPosture` et `validityEnvelope`. |
| **6. Quelles capacités mobilise-t-elle ?** | Sélectionner `kind == Capability`, parcourir le DAG `decomposesInto` et les liens `contributesTo` / `guarantees`. |
| **7. Comment ces capacités sont-elles implémentées ?** | Depuis une `Capability`, suivre les arêtes entrantes `contributesTo` (`L5_DESIGN`) puis `implements` (`L6_IMPLEMENTATION`) et les `DesignDecision` associées. |
| **8. Quelles preuves établissent la satisfaction des garanties ?** | Depuis une `Guarantee`, suivre les arêtes entrantes `verifies` et `supports` depuis `Evidence`, croisées avec `conditions` (`Assumption`) et `threatens` (`ThreatOrFailureMode`). |
| **9. Quelles sont ses limites, ses lacunes et ses hypothèses ?** | Filtrer `kind in {EpistemicFinding, Assumption, ThreatOrFailureMode}` U `epistemicStatus in {UNKNOWN, CONTRADICTED, HYPOTHETICAL}` U `satisfactionPosture != VERIFIED_IN_SCOPE`. |
| **10. Que risque-t-on de remettre en cause en la modifiant ?** | **Algorithme de *Blast Radius*** : depuis un nœud `X` (`L6`/`L5`), calculer la fermeture transitive inverse sur `{implements, dependsOn⁻¹, contributesTo, guarantees, mitigates}` jusqu'aux `Guarantee`, `InformationRepresentation` et `Responsibility` impactées. |

---

## 6. Règles d'intégrité vérifiées automatiquement (`validate_model.py`)

Un fichier JSON n'est reconnu comme instance valide de SRM v1 que s'il satisfait **conjointement** le schéma syntaxique JSON Schema et les 8 invariants sémantiques suivants :

1. **`INV-ID-1` (Unicité et stabilité)** : tous les identifiants de nœuds et de relations sont uniques et respectent le format `[A-Z]{3}(-[A-Z0-9]+)*-[a-z0-9-]+`.
2. **`INV-STRAT-1` (Cohérence Strate/Type)** : chaque `Node.kind` appartient exclusivement à la strate `Node.stratum` prescrite à la section 2.
3. **`INV-REF-1` (Intégrité référentielle)** : `Relation.source` et `Relation.target` référencent des identifiants de nœuds existants dans le modèle.
4. **`INV-DAG-1` (Acyclicité intra-strate)** : le sous-graphe induit par le prédicat `decomposesInto` ne contient aucun cycle et ne relie que des nœuds de même `stratum`.
5. **`INV-PROV-1` (Obligation de provenance)** : tout nœud ou relation de statut `DECLARED`, `INFERRED` ou `CONTRADICTED` possède au moins une référence de provenance valide (et, en mode `--verify-source-paths`, chaque fichier local cité existe réellement dans le dépôt cible et les numéros de lignes éventuels sont compris dans la taille réelle du fichier).
6. **`INV-ASSUR-1` (Rigueur d'assurance)** : toute `Guarantee` ayant `satisfactionPosture` égale à `VERIFIED_IN_SCOPE` ou `PARTIALLY_SUPPORTED` possède un `validityEnvelope` complet et au moins une preuve entrante (`verifies` ou `supports` depuis un nœud `Evidence`).
7. **`INV-CONTRA-1` (Cohérence des contradictions)** : tout nœud marqué `epistemicStatus: CONTRADICTED` est impliqué dans au moins une relation `contradicts` ou rattaché à un `EpistemicFinding` de type `ACTIVE_CONTRADICTION`.
8. **`INV-REP-1` (Qualification des représentations)** : tout nœud `InformationRepresentation` précise son `representationStage` et sa politique d'autorité (`authorityPolicy`).
9. **`INV-CONJ-1` (Résidu déontique des responsabilités — SRM v1.1)** : toute `Responsibility` évaluée (`satisfactionPosture != UNASSESSED`) explicite `attributes.uncoveredResidual` (liste des aspects du mandat humain non couverts par la conjonction des garanties rattachées, vide `[]` uniquement si couverture totale).
10. **`INV-CONJ-2` (Condition de falsification des garanties — SRM v1.1)** : toute `Guarantee` dont le statut n'est pas `UNKNOWN` explicite `attributes.violationCondition` (et ses éventuels `attributes.subjectIds` référencent des nœuds existants).
11. **`INV-CONJ-3` (Rôle causal dans la satisfaction — SRM v1.1)** : toute relation `guarantees` précise obligatoirement `causalRole` parmi `CONSTITUTIVE_NECESSARY` (sa défaillance viole la garantie), `ACCELERATING_OPTIMIZATION` (optimisation non autoritaire dont la perte préserve la sûreté/complétude) ou `DEFENSIVE_REDUNDANT` (défense en profondeur).
12. **`INV-CONJ-4` (Ciblage réfutationnel des preuves — SRM v1.1)** : tout nœud `Evidence` (hors dossier global `BENCHMARK_OR_QUALIFICATION_DOSSIER`) référence dans `attributes.testedMechanismIds` au moins un mécanisme/capacité/unité concrètement exercé (vérifié par intégrité référentielle), ainsi que ses éventuels `eliminatedThreatIds`.
13. **`INV-L6-1` & `INV-SCN-1` (Ancrage L6, Overlay Git et Parcours Causaux — SRM v1.2)** : toute `ImplementationUnit` précise `attributes.anchorRole` (`CAUSAL_ANCHOR` \| `STRUCTURAL_CONTAINER`) ; les `ProvenanceRef` peuvent distinguer `workingTreeState` (`COMMITTED_HEAD` \| `UNCOMMITTED_OVERLAY`) ; les `scenarios` (`SCN-*`) valident l'intégrité référentielle de tous les nœuds impliqués dans chaque étape.
