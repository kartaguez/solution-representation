# Phase 2 — Méthodologie Reproductible d'Analyse et de Construction de Représentation

Version : `1.0.0`
Métamodèle cible : [SRM v1](../model/02-metamodel-specification.md)
Protocole de confrontation associé : [02-confrontation-protocol.md](02-confrontation-protocol.md)
Spécification des agents : [brigade-specification.md](../agents/brigade-specification.md)

---

## 1. Objectif et postulat méthodologique

Construire la représentation d'un système existant à partir de sources hétérogènes (documents métier, spécifications d'époques diverses, code source, migrations SQL, configurations d'infrastructure, suites de tests, registres de dettes) expose à deux biais majeurs lorsqu'un analyste humain ou un agent IA unique lit tout simultanément :

1. **Le biais de rationalisation ascendante** : prêter au code une intention métier qu'il ne fait qu'approximer accidentellement, et transformer ses limitations techniques en « règles du domaine ».
2. **Le biais de projection descendante** : croire qu'une propriété décrite dans une spécification ou un README est effectivement implémentée et vérifiée dès lors qu'une classe porte un nom évocateur.

Pour neutraliser ces deux biais de manière **reproductible**, la méthodologie impose un **cloisonnement épistémique initial (extraction à triple aveugle)** suivi d'une **confrontation formelle** et d'une **épreuve contradictoire de recherche de contre-exemples**.

---

## 2. Classification préalable des sources hétérogènes (Échelle d'Autorité)

Tout dépôt logiciel mêle des artefacts de statuts épistémiques incompatibles. Avant toute extraction, les sources sont partitionnées en **cinq strates d'autorité documentaire** :

| Rang | Catégorie (`SourceTier`) | Contenu typique | Ce que cette source fait foi pour établir | Ce qu'elle ne suffit JAMAIS à prouver seule |
| :--- | :--- | :--- | :--- | :--- |
| **T0** | `EXTERNAL_FRAMING` | Cadrage métier externe, entretiens, `context/*`, réglementation | Réalité du monde extérieur (`L0`), finalités humaines (`L1`) et responsabilités attendues (`L2`). | Qu'une exigence est implémentée dans le dépôt étudié. |
| **T1** | `EXECUTABLE_TRUTH` | Code de production, schémas/migrations SQL actifs, configurations runtime (`docker-compose`, `application.yml`, scripts de démarrage) | Comportement réel programmé (`L6`), structure architecturale effective (`L5`), capacités effectivement réalisées (`L4`). | Pourquoi le mécanisme existe (`L1`/`L2`) ni s'il est exempt de bogues sous concurrence. |
| **T2** | `FALSIFICATION_HARNESS` | Tests unitaires, tests d'intégration, tests d'architecture (ArchUnit), scénarios E2E, contraintes SQL vérifiées à l'exécution | Preuves (`Evidence`) réfutant un ensemble précis de défaillances à l'intérieur des hypothèses du banc de test. | Qu'une propriété tient hors des hypothèses du harnais (ex. multi-nœuds si le test est mono-conteneur). |
| **T3** | `NORMATIVE_INTENT` | Spécifications actives (`SPEC-*`), documentation d'architecture courante, contrats d'API publiés (OpenAPI, Javadoc de contrat) | Intentions et garanties explicitement revendiquées (`DECLARED`) par les concepteurs. | Que le code implémente fidèlement la spécification sans écart ni régression. |
| **T4** | `OPERATIONAL_QUALIFICATION` | Rapports de qualification/certification, registres de dettes techniques connues, post-mortems, runbooks d'exploitation | Enveloppes de validité reconnues, réserves explicites, menaces connues (`ThreatOrFailureMode`), dettes actives. | L'absence d'autres dettes non répertoriées. |
| **T5** | `HISTORICAL_ARCHIVE` | Plans de migration achevés ou abandonnés, versions antérieures archivées (`docs/archive/`) | Traçabilité généalogique des décisions (`DesignDecision` / alternatives écartées). | **Aucune assertion active** : un écart entre `T5` et `T1` n'est pas une contradiction active, sauf si `T1` ou `T3` dépend encore de `T5`. |

---

## 3. Pipeline reproductible en 6 étapes

```mermaid
flowchart TD
    IN["Dépôt Cible + Contexte Métier"] --> S0["Étape 0 — Gel Git & Cartographie T0..T5\n(00-source-inventory.json)"]

    S0 -- "T0 + T3 uniquement" --> S1["Étape 1 — Extraction Descendante Isolée\nMonde L0 → Finalités L1 → Responsabilités L2 → Garanties attendues L3"]
    S0 -- "T1 uniquement" --> S2["Étape 2 — Extraction Ascendante en Aveugle\nImplémentation L6 → Conception L5 → Capacités réalisées L4 → Invariants déduits"]
    S0 -- "T2 + T4 (+ cibles T1)" --> S3["Étape 3 — Audit Probatoire Indépendant\nPreuves, propriétés falsifiées, hypothèses du harnais, dettes"]

    S1 --> O1["01-top-down-analysis.json"]
    S2 --> O2["02-bottom-up-analysis.json"]
    S3 --> O3["03-evidence-assessment.json"]

    O1 & O2 & O3 --> S4["Étape 4 — Confrontation & Synthèse SRM\nAlignement + Détection des 8 classes d'écarts"]
    S4 --> S5["Étape 5 — Red-Teaming & Contre-exemples\nMise à l'épreuve des garanties critiques"]
    S5 --> S6["Étape 6 — Validation Sémantique & Ancrage\nvalidate_model.py --verify-source-paths"]
    S6 --> OUT["Modèle SRM v1 Validé + Rapport de Confrontation"]
```

### Étape 0 — Ancrage immuable et Cartographie des sources (`Agent 0`)
1. Enregistrer le SHA Git exact (`git rev-parse HEAD`), l'état de l'arbre de travail (`git status --porcelain`) et interdire toute écriture dans le dépôt étudié.
2. Inventorier l'ensemble des répertoires, modules de build, schémas de persistance, descripteurs de déploiement, suites de tests et corpus documentaires.
3. Attribuer à chaque famille de fichiers son rang `T0` à `T5` et définir les **listes blanches de lecture** des étapes 1, 2 et 3.
4. Persister `00-source-inventory.json`.

### Étape 1 — Extraction Descendante à partir du Monde et des Intentions (`Agent 1`)
- **Entrées autorisées** : `T0` (`EXTERNAL_FRAMING`) et `T3` (`NORMATIVE_INTENT`). **Interdiction stricte** de lire le code de production `T1` ou les tests `T2`.
- **Démarche** :
  1. Modéliser le monde extérieur (`L0_WORLD`) : acteurs, phénomènes réels (distincts de leur saisie informatique !) et conventions sociales/mathématiques préexistantes.
  2. Identifier les finalités (`L1_PURPOSE`) et les responsabilités (`L2_RESPONSIBILITY`).
  3. Pour chaque responsabilité informationnelle, identifier les `InformationRepresentation` attendues : quel acte d'acquisition, quelle donnée doit faire autorité, quelles vues sont exposées aux acteurs.
  4. Extraire les garanties déclarées (`DECLARED`) ou logiquement exigées par le domaine (`INFERRED` ou `HYPOTHETICAL`), en distinguant garanties absolues dans leur périmètre et garanties conditionnelles.
  5. Consigner explicitement comme `UNKNOWN` toute question critique du domaine laissée silencieuse par les spécifications (ex. gestion des litiges, politique de rétention, comportement dégradé).
- **Sortie persistée** : `01-top-down-analysis.json`.

### Étape 2 — Extraction Ascendante à partir de la Matière Exécutable (`Agent 2`)
- **Entrées autorisées** : `T1` (`EXECUTABLE_TRUTH` : code source, migrations/schémas SQL, configurations d'exécution et de topologie). **Interdiction stricte** de s'appuyer sur la prose déclarative `T0`/`T3`.
- **Démarche** :
  1. Cartographier exhaustivement les unités d'architecture (`ImplementationUnit` de type `MODULE` et `RUNTIME_CONTAINER`), puis appliquer la **loi de granularité adaptative** : descendre aux classes, méthodes, tables/contraintes SQL et sujets de messagerie qui matérialisent l'état, les transitions transactionnelles, la concurrence, l'identification et le contrôle d'accès.
  2. Reconstituer les mécanismes et décisions d'architecture (`L5_DESIGN` : protocoles transactionnels, baux, fencing, stratégies de calcul, séparation des bases/rôles SQL) et les capacités effectivement offertes (`L4_CAPABILITY`).
  3. Déduire (`INFERRED`) les invariants réellement imposés par le code ou le SQL (types exacts, clés d'unicité, vérifications de version, gardes d'état) ainsi que les **hypothèses implicites** (`Assumption` avec `explicitness: IMPLICIT`) et les **modes de défaillance induits par l'architecture** (`ThreatOrFailureMode`).
- **Sortie persistée** : `02-bottom-up-analysis.json`.

### Étape 3 — Audit Falsificationniste des Preuves et des Réserves (`Agent 3`)
- **Entrées autorisées** : `T2` (`FALSIFICATION_HARNESS`), `T4` (`OPERATIONAL_QUALIFICATION`) et consultation ciblée des symboles `T1` invoqués par les tests.
- **Démarche** :
  1. Pour chaque famille de tests (unitaires, intégration SGBD, tests d'architecture, E2E) et chaque dossier de qualification, déterminer **quelle propriété précise ferait échouer le test** (`falsifiedProperty`) — un test qui vérifie qu'un mock est appelé ne prouve pas une transaction SQL réelle !
  2. Expliciter systématiquement les **hypothèses du harnais de vérification** (`harnessAssumptions` : ex. horloge locale unique, absence de latence réseau inter-hôtes, volumétrie réduite, conteneur unique PostgreSQL).
  3. Extraire toutes les réserves officielles, tests en quarantaine et dettes techniques documentées (`T4`) sous forme de `ThreatOrFailureMode` (*Defeaters*).
- **Sortie persistée** : `03-evidence-assessment.json`.

### Étape 4 — Confrontation et Synthèse du Graphe SRM (`Agent 4`)
- Applique le protocole formel de [02-confrontation-protocol.md](02-confrontation-protocol.md) pour aligner les entités des trois graphes partiels, qualifier la `satisfactionPosture` et la `validityEnvelope` de chaque garantie, et instancier les nœuds `EpistemicFinding` pour tout écart détecté.

### Étape 5 — Recherche Active de Contre-Exemples (`Agent 5`)
- Conformément à [analysis-principles.md](../.agents/rules/analysis-principles.md) (*« Rechercher activement les contre-exemples »*), un agent contradictoire examine chaque garantie jugée critique (`VERIFIED_IN_SCOPE` ou `PARTIALLY_SUPPORTED`) en cherchant des séquences d'entrelacement, de panne partielle, de course inter-composants ou d'écart sémantique monde/déclaration capables de la mettre en défaut.
- Tout scénario non éliminé par le code + les preuves dégrade la garantie vers `PARTIALLY_SUPPORTED` ou `REFUTED` et enrichit ses `residualDefeaters`.

### Étape 6 — Validation Sémantique et Vérification d'Ancrage Physique
- Exécution obligatoire de `validate_model.py` avec `--verify-source-paths` :
  - rejet immédiat de toute erreur de schéma JSON, de tout lien pendant, de tout cycle dans `decomposesInto`, de toute affirmation `DECLARED`/`INFERRED` dépourvue de provenance, ou de tout chemin/numéro de ligne inexistant dans le dépôt cible au SHA enregistré.

---

## 4. Règles de mise à jour incrémentale (Reprise et Évolution)

La représentation n'est pas un instantané jetable :
1. Lorsqu'un dépôt évolue d'une révision $r_1$ à $r_2$, `git diff --name-only r1..r2` identifie l'ensemble $\Delta F$ des fichiers modifiés.
2. Toute assertion (nœud ou relation) dont `provenance.path` appartient à $\Delta F$ est marquée `STALE` pour ré-inspection ciblée.
3. L'algorithme de **rayon d'impact ascendant (*Blast Radius*)** identifie toutes les `Guarantee` et `Responsibility` transitivement dépendantes des unités `L6` touchées : seules ces chaînes doivent être ré-auditées par les Agents 2, 3 et 4.
