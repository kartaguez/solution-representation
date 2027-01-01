# Comparaison Objective A/B des Plans d'Implémentation — Tâche B (POCOMA)

Date : `2027-01-01`
Plans comparés (générés à l'aveugle par deux sous-agents isolés sur le même énoncé exact) :
- **Bras A (Analyse directe, sans SRM ni MCP)** : [plan-A-direct.md](plan-A-direct.md)
- **Bras B (Assisté par `solution-representation-mcp` + `POCOMA_EVOLUTION_GUIDELINES.md`)** : [plan-B-srm-mcp.md](plan-B-srm-mcp.md)

---

## 1. Métriques quantitatives de coût (extraites directement des `transcript.jsonl`)

| Métrique mesurée | Bras A — Analyse Directe | Bras B — SRM + MCP + Guidelines | Écart (Bras B vs Bras A) |
| :--- | :---: | :---: | :---: |
| **Durée murale** | `242,0 s` (`4 min 02 s`) | **`192,0 s`** (`3 min 12 s`) | **-20,7 %** |
| **Tours de raisonnement** | `18` tours | **`14` tours** | **-22,2 %** |
| **Appels d'outils totaux** | `59` appels | **`41` appels** | **-30,5 %** |
| **Fichiers POCOMA lus directement** | `38` fichiers | **`22` fichiers** | **-42,1 %** |
| **Tokens de contexte totaux (`input + cache_read`)** | `1 601 820` tokens | **`851 456` tokens** | **-46,8 % (~1,9× moins)** |
| **Tokens d'entrée non cachés (`input_tokens`)** | `165 816` tokens | **`116 637` tokens** | **-29,7 %** |
| **Tokens de sortie (`output_tokens`)** | `29 607` tokens | **`25 585` tokens** | **-13,6 %** |

> **Constat coût** : à qualité architecturale globale comparable ou supérieure sur les garde-fous, le couplage **MCP + `POCOMA_EVOLUTION_GUIDELINES.md`** divise presque par deux la consommation de contexte (`-46,8 %`) et réduit de **`42 %`** le nombre de fichiers du dépôt à lire pour concevoir le plan.

---

## 2. Comparaison qualitative : « Esprit du code », angles morts et risques de dette

| Critère d'évaluation | Bras A — Analyse Directe | Bras B — SRM + MCP + Guidelines | Avantage |
| :--- | :--- | :--- | :---: |
| **Convergence sur « l'esprit du code »** (`domain-pot` pur en `Fraction`, glouton déterministe $O(k \log k)$, zéro migration SQL, zéro modif `pom.xml`, budget `ReadPot.fits()`, opacité `404` avant `503`) | Excellent — mais atteint au prix de 38 lectures de fichiers répartis sur de nombreux modules et tests. | Excellent — atteint directement grâce aux 10 conventions `CNV-*` (`POCOMA_EVOLUTION_GUIDELINES.md`) avec 22 lectures ciblées seulement. | **Bras B (efficience)** |
| **Résolution de la vraie contradiction documentaire `404`/`503` (`FND-t3-contradiction-minversion-503-vs-404`)** | **MANQUÉE** : met à jour uniquement `docs/v3/*.md` (`L7_Local_Playground_Public_API.md`, `SPEC-04/06/10`) et **oublie** `docs/guides/queries.md:20,67` et `docs/reference/api.md:40` qui contiennent la contradiction active ! | **CATCH COMPLET** : identifie et corrige exactement `docs/guides/queries.md:20,67`, `docs/reference/api.md:40` et `L7_Local_Playground_Public_API.md`, sans modifier inutilement les `SPEC-*` déjà justes. | **Bras B (net)** |
| **Conscience des risques opérationnels et défauts de preuve (`BLIND-02`, `CE-04`, `V5__projection_availability`)** | **Partiel / Inexact sur `Q`** : affirme que la lecture tourne à **`2 permits SQL`** (valeur par défaut Java), sans savoir que la config déployée `http-read.properties` est à **`Q=8`** sous `-Xmx512m` (`BLIND-02`). | **Complet et exact** : intègre `BLIND-02` (`Q=8` vs `Q=2`), `CE-04` (croissance `BigInteger`), `BLIND-01` (interdiction des tests tautologiques) et réfute explicitement l'alternative piégeuse de lire `read_availability_*`. | **Bras B (net)** |
| **Détection des tests « registre fermé » de composition HTTP (`HttpCompositionPostgresTest` & `MonolithHttpCompositionPostgresTest`, 10 → 12 routes)** | **CATCH COMPLET** : détecte que les deux tests de composition vérifient un ensemble fermé exact de 10 routes et planifie leur mise à jour à 12 routes + la vérification `runtime-monolith`. | **MANQUÉ dans le plan** : `HttpCompositionPostgresTest` échouera dès le premier run de la tranche `WEB` et `MonolithHttpCompositionPostgresTest` lors du gate monolith, imposant un aller-retour correctif. | **Bras A (net)** |
| **Discipline `Reactor_Verification_Policy.md`** | Déclare bien `WEB` + `MonolithHttpCompositionPostgresTest`, mais recommande `architecture-tests` en clôture de lot alors qu'aucun `pom.xml` ni frontière ne change (§17.2). | Déclare strictement `WEB`, `architecture-tests: NOT REQUIRED` et `FULL: NOT REQUIRED` avec conditions d'escalade explicites (§17.2), mais oublie l'impact test sur `runtime-monolith`. | **Égalité nuancée** |
| **Choix de routes & nommage** | `/pots/{potId}/settlement` (`Transfer(from, to, amount)`). | `/pots/{potId}/settlement-proposals` (`SettlementTransfer(payerId, payeeId, amount)`). | *Équivalent (arbitrage produit)* |

---

## 3. Enseignement scientifique majeur tiré de ce comparatif (avant même de coder)

1. **Pourquoi le Bras B a produit un plan « dans l'esprit du code » à moitié prix** :
   - Les `10 conventions` de [POCOMA_EVOLUTION_GUIDELINES.md](../../analyses/pocoma/model/POCOMA_EVOLUTION_GUIDELINES.md) et le radar épistémique du MCP ont immédiatement transmis au Bras B les choix tacites et les pièges documentaires de POCOMA qu'un agent sans MCP met 38 lectures à redécouvrir partiellement (tout en ratant `queries.md`, `api.md` et `Q=8`).
2. **Pourquoi le Bras A a battu le Bras B sur un point précis (`expectedRoutes` 10 → 12)** :
   - Parce que les **tests de registre fermé** (*closed-set contract tests* comme `HttpCompositionPostgresTest` / `MonolithHttpCompositionPostgresTest`) n'étaient pas encore indexés dans SRM comme `Evidence` ou `CNV-*` rattachée à `ReadController`.
   - **Action d'amélioration immédiate identifiée pour SRM** : tout test qui vérifie une liste fermée d'endpoints, de modules ou de compteurs de tests (`HttpCompositionPostgresTest`, `MonolithHttpCompositionPostgresTest`, `test_verification.py`) doit être indexé comme garde-fou d'évolution sur le composant correspondant.

---

## 4. Protocole proposé pour l'étape suivante (Implémentation A/B isolée)

Pour exécuter ensuite **les deux implémentations en conditions réelles** sans jamais altérer ta branche `main` ni ton overlay local `S1-00` dans `/Users/julien.guezennec/Dev/projects/pocoma` :

1. Créer **deux `git worktree` temporaires isolés** à partir de `HEAD` (`f52ac322`) dans un répertoire dédié (ex. `.worktrees/ab-impl-A` et `.worktrees/ab-impl-B`) — ou sur un clone temporaire local.
2. Lancer deux agents de codage isolés :
   - **Implémenteur A** exécutant strictement `plan-A-direct.md` (sans SRM ni MCP) dans le worktree A ;
   - **Implémenteur B** exécutant strictement `plan-B-srm-mcp.md` (avec `POCOMA_EVOLUTION_GUIDELINES.md` + MCP) dans le worktree B.
3. Mesurer et comparer objectivement en sortie :
   - **Coût réel** (tokens, tours, temps, nombre de cycles de compilation/correction Maven) ;
   - **Qualité & conformité** (résultats de la tranche `WEB`, `MonolithHttpCompositionPostgresTest`, `architecture-tests`) ;
   - **Niveau de dette en sortie** (contradictions documentaires résiduelles, fidélité aux conventions de POCOMA, propreté du diff, couverture réelle vs tests tautologiques).
