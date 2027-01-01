# Architecture et Gouvernance de la Brigade d'Agents Spécialisés

Version : `1.0.0`
Fiches individuelles des agents :
- [00-source-cartographer.md](00-source-cartographer.md)
- [01-top-down-intent-analyst.md](01-top-down-intent-analyst.md)
- [02-bottom-up-impl-analyst.md](02-bottom-up-impl-analyst.md)
- [03-evidence-assessor.md](03-evidence-assessor.md)
- [04-confrontation-arbiter.md](04-confrontation-arbiter.md)
- [05-counter-example-hunter.md](05-counter-example-hunter.md)

---

## 1. Principes d'organisation multi-agents

La brigade d'analyse n'est pas découpée par couche technologique (« un agent Java », « un agent SQL », « un agent Docker »), car un tel découpage brise les chaînes causales transversales et reproduit les silos techniques. Elle est découpée par **posture épistémique**, afin que l'architecture multi-agents matérialise physiquement la méthode scientifique de confrontation :

1. **Isolation de contexte (*Epistemic Firewall*)** : les agents `01-top-down-intent-analyst`, `02-bottom-up-impl-analyst` et `03-evidence-assessor` s'exécutent dans des contextes de conversation séparés, en parallèle, à partir du seul manifeste produit par `00-source-cartographer`. Aucun des trois ne voit les sorties des deux autres.
2. **Interdiction de mutation du sujet d'étude** : tous les agents opèrent en **lecture seule stricte** vis-à-vis du dépôt analysé. Seul le workspace `solution-representation` reçoit les artefacts JSON/Markdown produits.
3. **Contrats d'interface typés** : les agents ne communiquent pas par prose libre ambiguë, mais par fichiers JSON persistés sur disque, conformes à des sous-schémas explicites de SRM v1, permettant l'audit humain intermédiaire et la reprise sur interruption.
4. **Boucle contradictoire bornée** : l'Arbitre de Confrontation (`04`) et le Chasseur de Contre-exemples (`05`) interagissent en au plus **deux cycles de raffinement** (Évaluation initiale → Défi contradictoire avec preuves code/SQL → Arbitrage final consolidé) afin de garantir la terminaison tout en éliminant les angles morts.

---

## 2. Vue synoptique de la Brigade

| Agent | Rôle | Sources autorisées | Sources interdites | Sortie persistée |
| :--- | :--- | :--- | :--- | :--- |
| **`00-source-cartographer`** | Cartographe & Gardien de Provenance | Arborescence complète + métadonnées Git (`HEAD`, `status`) | Modification quelconque du dépôt cible | `00-source-inventory.json` |
| **`01-top-down-intent-analyst`** | Analyste Monde, Finalités & Engagements | Manifeste `00` + sources `T0` (cadrage) et `T3` (specs/docs actives) | `T1` (code/SQL), `T2` (tests), `T5` (archives obsolètes) | `01-top-down-analysis.json` |
| **`02-bottom-up-impl-analyst`** | Analyste Implémentation, Architecture & Invariants | Manifeste `00` + sources `T1` (`pom.xml`, Java, SQL, configs runtime) | `T0` (cadrage), `T3` (prose déclarative), `T5` | `02-bottom-up-analysis.json` |
| **`03-evidence-assessor`** | Auditeur Falsificationniste des Preuves & Dettes | Manifeste `00` + `T2` (tests), `T4` (rapports, dettes) + symboles `T1` testés | Validation aveugle sur la foi de `T3` | `03-evidence-assessment.json` |
| **`04-confrontation-arbiter`** | Arbitre d'Alignement & Compilateur SRM | Sorties `00`, `01`, `02`, `03`, `05` + vérification ponctuelle `T1..T5` | Inventer une spécification absente | `pocoma-solution-model.json` + rapport |
| **`05-counter-example-hunter`** | Chasseur Adversaire de Contre-exemples | Modèle candidat de `04` + accès lecture complète `T0..T4` | Modifier la posture sans citer de mécanisme ou lacune précise | `counter-examples-audit.json` (intégré par `04`) |

---

## 3. Règles de collaboration et protocole d'orchestration

1. **Séquence d'exécution** :
   - **Vague 1 (Séquentielle)** : exécution de `00-source-cartographer` → validation que le SHA Git est gelé et que toutes les sources sont classées `T0..T5`.
   - **Vague 2 (Parallèle en aveugle)** : lancement simultané en sous-agents isolés de `01-top-down-intent-analyst`, `02-bottom-up-impl-analyst` et `03-evidence-assessor`.
   - **Vague 3 (Synthèse initiale)** : `04-confrontation-arbiter` ingère les trois sorties, résout les alignements, applique la matrice de confrontation (C1–C9) et produit une version candidate du graphe SRM v1.
   - **Vague 4 (Épreuve contradictoire)** : `05-counter-example-hunter` attaque les garanties prioritaires (notamment celles classées `VERIFIED_IN_SCOPE` ou touchant aux axes critiques de l'étude) et remet ses *defeaters* sourcés à `04-confrontation-arbiter`.
   - **Vague 5 (Clôture formelle)** : `04-confrontation-arbiter` intègre les contre-exemples avérés, compile le modèle final et exécute `validate_model.py --verify-source-paths`. Tant que le validateur retourne un code de sortie non nul, la phase **ne peut pas** être déclarée terminée.

2. **Règle de résolution des désaccords entre agents** :
   - Sur *ce qui est attendu du point de vue humain*, `01` prime (mais un silence des sources reste `UNKNOWN`, jamais inventé).
   - Sur *ce que la machine exécute réellement*, `02` (code + SQL actif `T1`) prime toujours sur la documentation `T3` : si `T3` dit $X$ et `T1` exécute $\neg X$, l'assertion documentaire passe à `CONTRADICTED` et la garantie associée est `REFUTED` ou restreinte.
   - Sur *ce qui est effectivement vérifié*, `03` et `05` priment sur `02` : un mécanisme élégant sans test falsifiant le scénario d'échec reste `UNASSESSED` ou `PARTIALLY_SUPPORTED`.

---

## 4. Critères globaux de terminaison de la Brigade

Une campagne d'analyse par la brigade se termine si et seulement si les 6 conditions suivantes sont réunies :
1. **Couverture structurelle complète** : 100 % des modules et runtimes inventoriés par l'Agent `00` sont représentés ou explicitement rattachés dans le graphe `L6`.
2. **Couverture téléologique complète** : toutes les responsabilités et questions du cadrage initial (`T0`) possèdent une trace explicite dans le modèle (y compris sous forme de `KNOWLEDGE_GAP_UNKNOWN` ou `GUARANTEE_WITHOUT_MECHANISM` lorsqu'elles ne sont pas satisfaites).
3. **Convergence contradictoire** : tous les *defeaters* soulevés par l'Agent `05` ont été soit réfutés par une preuve précise du code/SQL (`file:line`), soit intégrés dans `validityEnvelope.residualDefeaters` et `ThreatOrFailureMode`.
4. **Zéro erreur au validateur formel** : `validate_model.py --verify-source-paths` retourne `0` erreur de schéma, `0` erreur sémantique et `0` chemin/ligne invalide.
5. **Intégrité du sujet** : `git status --porcelain` sur le dépôt étudié est identique à l'état capturé à l'Étape 0.
6. **Persistance de reprise** : `STATE.md` et `DECISIONS.md` reflètent fidèlement les artefacts produits.
