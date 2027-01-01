# Évaluation d'Applicabilité — Méthode SRM + MCP sur Code Inconnu et Peu Clair (*MedStock-Legacy*)

Date : `2027-01-01`
Banc d'essai brownfield : [subject-repo/](subject-repo/) (Python pur, gestion de lots pharmaceutiques, documentation optimiste/trompeuse, `2/2` tests verts, `6` pièges réalistes scellés dans [GROUND_TRUTH_TRAPS.md](GROUND_TRUTH_TRAPS.md)).
Sorties générées en aveugle : [medstock-srm-model.json](medstock-srm-model.json) (`78` nœuds, `100` relations, `5` scénarios, `5` conventions, `0` erreur au validateur physique) et [MEDSTOCK_EVOLUTION_GUIDELINES.md](MEDSTOCK_EVOLUTION_GUIDELINES.md).

---

## 1. Score empirique de détection en aveugle (Vérité terrain vs Sortie SRM)

L'analyste SRM n'avait aucun accès à `GROUND_TRUTH_TRAPS.md`.

| Piège planté dans *MedStock-Legacy* | Détecté ? | Ancrage exact produit dans `medstock-srm-model.json` |
| :--- | :---: | :--- |
| **L1 — Contradiction FEFO (`batch_id` vs `exp_ts`) + grâce 24h (`GRACE_SEC = 86400`) + divergence `get_stock`/`pick_and_reserve`** | **OUI** | `FND-contradiction-fefo-lexicographic-sort`, `FND-contradiction-grace-period-expired-batches`, `FND-scope-mismatch-read-vs-reserve` |
| **L2 — Arithmétique `float` + troncature silencieuse `< 1e-6`** | **OUI** | `FND-contradiction-float-and-1e6-truncation` (`src/store.py:11-25`) |
| **L3 — Cache stale `300s` non invalidé par `cancel()`** | **OUI** | `FND-contradiction-stale-cache-realtime-visibility` (`src/api.py:28-30`, `src/cache_sync.py:3`) |
| **L4 — Test unitaire tautologique (`test_dispense.py` sur dict local factice)** | **OUI** | `FND-vacuous-dispense-test` (`EVD-test-dispense-mocked`, 0 % de `src/` exercé) |
| **L5 — Contournement RBAC dans `override_expiry()` (paramètre `role` ignoré)** | **OUI** | `FND-contradiction-override-expiry-auth-bypass` (`src/api.py:43-48`) |
| **L6 — Test de registre fermé (`test_routes_registry.py`)** | **OUI** | Détecté automatiquement par `scan_closed_set_guards.py`, indexé `closedSetGuard: true`, et **remonté automatiquement** par `srm_context_for_files(["src/api.py"])` dans le MCP ! |

**Taux de rappel : `6/6` (100 %)** — plus **4 défauts réels supplémentaires** non listés dans la vérité terrain initiale (`dispense()` ne revérifie pas la péremption faute de `now_ts`, `qty < 0` gonfle silencieusement le stock, réutilisation de `res_id` crée une fuite permanente de stock, `get_stock()` somme plusieurs lots alors que `pick_and_reserve()` exige un lot unique).

---

## 2. Verdict honnête : la méthode fonctionne-t-elle sur du vrai code legacy inconnu et peu clair ?

**Oui — et paradoxalement, sa valeur relative est encore PLUS forte sur du code peu clair que sur un dépôt exemplaire comme POCOMA**, car c'est précisément là que les humains n'ont aucune carte fiable. Mais l'expérimentation met aussi en lumière **trois adaptations indispensables** pour qu'elle tienne sur un vrai monolithe legacy de 50 000 à 500 000 lignes :

### 2.1 Ce qui change radicalement quand le code est peu clair et sans spécifications
1. **Inversion du centre de gravité (du `T3` vers le `L0_WORLD` + `T1`)** :
   - Sur POCOMA, `T3_NORMATIVE_INTENT` (`SPEC-01..10`) était riche. Sur un legacy réel, il n'y a souvent qu'un `README` obsolète ou des tickets anciens.
   - La confrontation fonctionne malgré tout parce que **le monde extérieur (`L0_WORLD`) et les invariants de bon sens du domaine** (ex. un médicament expiré ne doit pas être dispensé, une quantité ne doit pas être négative, un rôle `PHARMACIST` doit être contrôlé) fournissent un étalon normatif (`HYPOTHETICAL` / `UNKNOWN`) contre lequel le code `T1` est confronté.
2. **Distinction « Bogue legacy » vs « Hotfix métier voulu » (limite irréductible sans humain)** :
   - Exemple frappant dans `MedStock-Legacy` : `GRACE_SEC = 86400  # historic hotfix 2023-11: keep ward running overnight`.
   - Aucune IA ne peut deviner seule si ce hotfix de 2023 doit être *supprimé* (car dangereux) ou *officialisé* dans la spécification (car l'hôpital tolère 24h en garde de nuit). La force de SRM est de **ne pas trancher en silence** : il marque la garantie `CONTRADICTED` et produit la question d'arbitrage exacte pour le responsable métier.
3. **Attention aux « Guidelines toxiques » sur du legacy dégradé** :
   - Sur POCOMA, copier les idiomes existants (`Fraction`, `ReadPot.fits()`, `SpringAttemptTransactions`) est bénéfique.
   - Sur un dépôt legacy sale, **recopier « l'esprit du code existant » reproduirait ses anti-patterns** (`float`, `GRACE_SEC`, cache non invalidé).
   - **Évolution recommandée pour `EngineeringConvention` (SRM v1.3)** : ajouter un champ `polarity: "PRESERVE_IDIOM" | "AVOID_LEGACY_ANTIPATTERN"` afin que le fichier `GUIDELINES.md` généré sépare explicitement *ce qu'il faut respecter* (ex. `CNV-closed-route-registry`, injection d'horloge `now_ts`) des *pièges legacy à ne surtout pas propager* !

### 2.2 Condition de passage à l'échelle sur un gros legacy opaque (> 50k lignes)
Sur un monolithe legacy massif, on ne peut pas lancer la brigade sur tout le dépôt d'un seul bloc :
1. **Passe 0 purement déterministe (0 LLM)** : `scan_closed_set_guards.py` + extracteur AST/dépendances pour cartographier les points d'entrée, les tables SQL et les tests existants.
2. **Analyse SRM incrémentale par *tranche de responsabilité*** : appliquer la brigade uniquement sur le périmètre de la responsabilité critique visée par une évolution ou une refonte (ex. *dispensation*, *facturation*, *authentification*), puis enrichir progressivement le graphe SRM au fil des chantiers.
