# Plan d'implémentation — Propositions de remboursement (Settlement Proposals) & Clarification `minVersion` (`404` vs `503`)

## 1. Synthèse exécutive et principes directeurs

Ce plan couvre deux évolutions conjointes sur `/Users/julien.guezennec/Dev/projects/pocoma` :

1. **Propositions de remboursement (`Settlement Proposals`)** : calcul pur et déterministe de virements de remboursement exacts à partir des soldes comptables `PotBalance(P, V)`, exposé en lecture HTTP sur `/api/v3/pots/{potId}/settlement` (courant avec `minVersion`) et `/api/v3/pots/{potId}/versions/{version}/settlement` (historique exact `V`).
2. **Clarification et alignement de la sémantique `minVersion` (`404` vs `503`)** : formalisation sans ambiguïté de la règle d'opacité sécuritaire (`404` tant que l'autorisation n'est pas prouvée en READ, y compris pour un nouveau Pot non encore matérialisé ou un participant nouvellement rattaché dont la version `V` n'est pas encore projetée ; `503` uniquement après autorisation prouvée), avec alignement du code, des tests et de la documentation publique et normative.

### Invariants architecturaux strictement préservés
- **Catalogue Maven figé** : **0 nouveau module**, **0 modification de `pom.xml`** (les 43 modules et 187 arêtes productives vérifiés par `L7ReactorArchitectureTest` restent intacts).
- **Schéma SQL figé** : **0 nouvelle table, 0 migration Flyway** (les 64 artefacts SQL contrôlés par `L7ReactorArchitectureTest` restent intacts). Le calcul s'effectue à la volée côté READ à partir de `PotVersion` (`readShareholders`) et `PotBalance(P, V)` déjà matérialisés.
- **Séparation WRITE / READ** : aucune lecture WRITE synchrone depuis la Supra READ.
- **Fidélité comptable exacte** : arithmétique rationnelle exacte `Fraction` (`BigInteger` irréductible, dénominateur strictement positif), zéro flottant, zéro arrondi.
- **Opacité sécuritaire (SEC-01 / SPEC-06 §4 & §9)** : authentification (`401`) → résolution `CurrentBinding` + autorisation à la version pertinente (`404` uniforme) → contrôle `minVersion` et complétude des dépendances (`503`).

---

## 2. Architecture cible — Modules Maven et classes à créer / modifier

Aucune arête de dépendance Maven n'a besoin d'être ajoutée : les dépendances existantes entre `domain-pot`, `contract-read-query`, `engine-read-pot`, `engine-read-execution`, `supra-web-read` et `compose-web-read-postgres` suffisent intégralement.

| Module Maven | Action | Classe / Fichier exact | Responsabilité |
|---|---|---|---|
| `domain-pot` | **Créer** | `src/main/java/com/kartaguez/pocoma/domain/pot/PotSettlementCalculator.java` | Calcul pur, exact et déterministe des virements de remboursement (`Transfer`, `Proposal`, `calculate(...)`). |
| `domain-pot` | **Créer** | `src/test/java/com/kartaguez/pocoma/domain/pot/PotSettlementCalculatorTest.java` | Tests unitaires exhaustifs (conservation exacte, permutations, `BigInteger` > 64 bits, cas vides/nuls, bornes `k - 1`, tie-breakers). |
| `contract-read-query` | **Modifier** | `src/main/java/com/kartaguez/pocoma/contract/readquery/ReadPotResult.java` | Ajouter les records `SettlementTransfer(UUID fromShareholderId, UUID toShareholderId, Fraction amount)` et `Settlement(UUID potId, List<SettlementTransfer> transfers)`. |
| `contract-read-query` | **Modifier** | `src/main/java/com/kartaguez/pocoma/contract/readquery/PotRead.java` | Ajouter `settlementCurrent(ExternalIdentity, String, UUID, long)` et `settlementAt(ExternalIdentity, String, UUID, long)` à `PotRead.Queries`. |
| `contract-read-query` | **Modifier** | `src/main/java/com/kartaguez/pocoma/contract/readquery/SnapshotRead.java` | Ajouter `settlementCurrent(..., RecoveryReadContext)` et `settlementAt(..., RecoveryReadContext)`. |
| `engine-read-pot` | **Modifier** | `src/main/java/com/kartaguez/pocoma/engine/read/pot/ReadPot.java` | Implémenter `settlementCurrent(...)` et `settlementAt(...)` ; étendre `fits(...)` avec le budget `Settlement` ; clarifier par Javadoc/commentaires explicites l'ordre de contrôle `minVersion` (`404` avant autorisation vs `503` après autorisation). |
| `engine-read-pot` | **Créer** | `src/test/java/com/kartaguez/pocoma/engine/read/pot/ReadPotTest.java` | Tests unitaires dédiés à `ReadPot` : `settlementCurrent`/`settlementAt`, budget `fits`, et matrice complète `minVersion` (`404` nouveau Pot, `404` nouvellement rattaché à `W < V`, `503` autorisé à `W < V`, `404` supprimé/détaché). |
| `engine-read-execution` | **Modifier** | `src/main/java/com/kartaguez/pocoma/engine/read/execution/ReadExecution.java` | Implémenter `settlementCurrent` et `settlementAt` avec validation pré-quota, sémaphore SQL, deadline HTTP 5s et télémétrie (`"settlement_current"`, `"settlement_version"`). |
| `engine-read-execution` | **Modifier** | `src/test/java/com/kartaguez/pocoma/engine/read/execution/ReadExecutionTest.java` | Vérifier le partage de quota, le refus pré-quota sur entrées invalides (`minVersion < 0`, `version < 1`) et la libération sur erreur technique pour `settlementCurrent`/`settlementAt`. |
| `compose-web-read-postgres` | **Modifier** | `src/main/java/com/kartaguez/pocoma/compose/web/read/ReadFacadeComposition.java` | Déléguer `settlementCurrent` et `settlementAt` dans `SnapshotReader` vers `ReadPot`. |
| `supra-web-read` | **Modifier** | `src/main/java/com/kartaguez/pocoma/supra/web/read/ReadDtos.java` | Ajouter `SettlementTransfer`, `Settlement` et le mapper `ReadDtos.settlement(...)` (allowlist stricte, rationnels `{n, d}`). |
| `supra-web-read` | **Modifier** | `src/main/java/com/kartaguez/pocoma/supra/web/read/ReadController.java` | Exposer `GET /api/v3/pots/{potId}/settlement` (avec query `minVersion` optionnel) et `GET /api/v3/pots/{potId}/versions/{version}/settlement` (sans query param). |
| `supra-web-read` | **Modifier** | `src/main/java/com/kartaguez/pocoma/supra/web/read/ReadTransport.java` | Mettre à jour `classifyPotUri(String uri)` pour classifier `/settlement` en `"settlement_current"` et `"settlement_version"`. |
| `supra-web-read` | **Modifier** | `src/test/java/com/kartaguez/pocoma/supra/web/read/ReadTransportUnitTest.java` | Couvrir `classify(...)` pour les deux nouvelles routes `/settlement`. |
| `runtime-web-read` | **Modifier** | `src/test/java/com/kartaguez/pocoma/HttpCompositionPostgresTest.java` | Mettre à jour `expectedRoutes` (10 → **12 routes**) avec les deux routes `/settlement`. |
| `runtime-web-read` | **Modifier** | `src/test/java/com/kartaguez/pocoma/ReadHttpContractTest.java` | Ajouter les tests HTTP PostgreSQL complets pour `/settlement` (courant + historique + opacité + rationnels exacts + budget + `no-store`) et la matrice complète `minVersion` (`404` vs `503` pour nouveau Pot, participant nouvellement rattaché, détaché, supprimé, tiers). |
| `runtime-monolith` | **Modifier** | `src/test/java/com/kartaguez/pocoma/MonolithHttpCompositionPostgresTest.java` | Mettre à jour `expectedRoutes` (10 → **12 routes**). |
| Documentation (`docs/v3/`) | **Modifier** | `L7_Local_Playground_Public_API.md`, `SPEC-04_Read_Projections.md`, `SPEC-06_Supra_Contracts.md`, `SPEC-10_Test_Certification.md` | Documenter les deux routes `/settlement` et lever explicitement les ambiguïtés `404` vs `503` autour de `minVersion` (nouveau Pot, participant nouvellement rattaché, polling client). |

---

## 3. Conception détaillée — Évolution 1 : Propositions de remboursement

### 3.1 Modèle de domaine (`domain-pot`)

Créer `com.kartaguez.pocoma.domain.pot.PotSettlementCalculator` (pure, sans état, sans dépendance hors `java.*` et `com.kartaguez.pocoma.domain.pot.*`, respectant `HexagonalArchitectureTest.potAndIdentityDomainsOwnTheirCanonicalTypesAndPureFunctions()`).

```java
public final class PotSettlementCalculator {
    public record Transfer(ShareholderId from, ShareholderId to, Fraction amount) {
        public Transfer {
            Objects.requireNonNull(from, "from");
            Objects.requireNonNull(to, "to");
            Objects.requireNonNull(amount, "amount");
            if (from.equals(to)) {
                throw new IllegalArgumentException("Self-transfer forbidden");
            }
            if (amount.numerator().signum() <= 0) {
                throw new IllegalArgumentException("Positive transfer amount required");
            }
        }
    }

    public record Proposal(PotId potId, long version, List<Transfer> transfers) {
        public Proposal {
            Objects.requireNonNull(potId, "potId");
            if (version < 1) {
                throw new IllegalArgumentException("Positive version required");
            }
            transfers = List.copyOf(Objects.requireNonNull(transfers, "transfers"));
        }
    }
}
```

Méthodes exposées :
- `public List<Transfer> compute(Map<ShareholderId, Fraction> balances)` : point d'entrée pur réutilisable depuis `ReadPot` (conversion `UUID -> ShareholderId`) et depuis les tests domaine.
- `public Proposal calculate(PotBalanceCalculator.Balances balances)` : délègue à `compute(balances.values())`.

### 3.2 Types numériques et préconditions comptables

- **Type numérique unique** : `com.kartaguez.pocoma.domain.pot.value.Fraction` (rationnel canonique exact `BigInteger / BigInteger`, irréductible, dénominateur `> 0`, zéro = `0/1`). Aucun `double`, `float` ni `BigDecimal` arrondi.
- **Convention de signe** (conforme à `PotBalanceCalculator` et `SPEC-01 §4`) :
  - `balance > 0` → créancier (reçoit un remboursement, rôle `to`).
  - `balance < 0` → débiteur (émet un remboursement, rôle `from`, dette = `Fraction.ZERO.subtract(balance) > 0`).
  - `balance == 0` → déjà soldé (y compris les Shareholders supprimés ou non impliqués dans les dépenses actives) : **exclu** des virements.
- **Validation stricte d'entrée** :
  - `balances != null`, aucune clé ni valeur `null`.
  - Somme exacte `balances.values().stream().reduce(Fraction.ZERO, Fraction::add)` doit être égale à `Fraction.ZERO` ; sinon `IllegalArgumentException("Unbalanced vector")`.

### 3.3 Choix algorithmique et ordonnancement déterministe

#### Compromis : Glouton déterministe vs minimisation NP-difficile
Minimiser absolument le nombre de virements revient à partitionner les soldes en un nombre maximal de sous-ensembles de somme nulle (problème **NP-difficile**, réduction à *Subset Sum*). Un algorithme exact exponentiel exposerait la lecture HTTP synchrone (bornée à 5 s et 2 permits SQL) à un risque de latence non bornée / DoS CPU sur des Pots de 50–100+ Shareholders.

#### Algorithme retenu : Appariement glouton des extrêmes (*Largest Debtor ↔ Largest Creditor*)
1. Construire deux ensembles ordonnés (deux `PriorityQueue<Entry>` où `Entry(ShareholderId id, Fraction remaining)`) :
   - `debtors` : tous les Shareholders avec `balance < 0`, `remaining = -balance > 0`.
   - `creditors` : tous les Shareholders avec `balance > 0`, `remaining = balance > 0`.
2. **Comparateur total déterministe** pour chaque file :
   - Clé primaire : `remaining` **décroissant** (`b.remaining().compareTo(a.remaining())`).
   - Clé secondaire (tie-breaker canonique) : `ShareholderId` **croissant** en ordre UUID non signé 128-bit (`Long.compareUnsigned(msbA, msbB)` puis `Long.compareUnsigned(lsbA, lsbB)` — identique à `SubobjectKey.compareUuid` et à l'ordre lexicographique de `UUID.toString()`).
3. **Boucle principale** (tant que `!debtors.isEmpty() && !creditors.isEmpty()`) :
   - `d = debtors.poll()`, `c = creditors.poll()`.
   - `cmp = d.remaining().compareTo(c.remaining())`.
   - Si `cmp == 0` : émettre `Transfer(d.id(), c.id(), d.remaining())` (les deux sont soldés).
   - Si `cmp < 0` (`d < c`) : émettre `Transfer(d.id(), c.id(), d.remaining())` et réinsérer `(c.id(), c.remaining().subtract(d.remaining()))` dans `creditors`.
   - Si `cmp > 0` (`d > c`) : émettre `Transfer(d.id(), c.id(), c.remaining())` et réinsérer `(d.id(), d.remaining().subtract(c.remaining()))` dans `debtors`.
4. **Postcondition interne défensive** : à la sortie de la boucle, `debtors.isEmpty() && creditors.isEmpty()` est garanti mathématiquement par la somme nulle exacte ; vérifier par garde explicite (`if (!debtors.isEmpty() || !creditors.isEmpty()) throw new IllegalStateException("Residual imbalance")`).
5. **Ordonnancement canonique de sortie** :
   - Trier la liste finale des virements par `(amount DESC, from ASC (UUID unsigned), to ASC (UUID unsigned))` afin de présenter les virements les plus significatifs en premier tout en garantissant un ordre total reproductible.

#### Propriétés garanties
- **Nombre de virements borné** : au plus `max(0, k - 1)` virements où `k` est le nombre de Shareholders de solde non nul (`0` si `k == 0`).
- **Complexité** : $O(k \log k)$ opérations rationnelles, $O(k)$ mémoire auxiliaire (pour $k = 100$ : $\le 99$ itérations, exécution sub-milliseconde).
- **Conservation exacte** : pour tout Shareholder $s$, $\sum_{t.to = s} t.amount - \sum_{t.from = s} t.amount = balance(s)$ exactement en `Fraction`.
- **Invariance par permutation** : résultat bit-à-bit identique quel que soit l'ordre d'itération de la `Map` d'entrée.
- **Unicité des couples `(from, to)`** : chaque itération élimine au moins un acteur, donc un même couple `(from, to)` n'apparaît jamais deux fois.

### 3.4 Contrats HTTP (`/api/v3/...`), DTO, opacité et limites de budget/mémoire

#### Nouvelles routes HTTP (`ReadController`)

| Méthode et route | Query params autorisés | Headers requis | Sémantique |
|---|---|---|---|
| `GET /api/v3/pots/{potId}/settlement` | `minVersion` (optionnel, défaut `0`, `0\|[1-9][0-9]{0,18}`) | `Authorization: Bearer <jwt>`, `X-Pocoma-Binding-Token: <token>` | Propositions de remboursement pour la version courante `W >= minVersion`. |
| `GET /api/v3/pots/{potId}/versions/{version}/settlement` | Aucun (tout query param → `400`) | `Authorization: Bearer <jwt>`, `X-Pocoma-Binding-Token: <token>` | Propositions de remboursement pour la version historique exacte `V` (`V >= 1`, jamais de substitut courant). |

#### Schéma JSON de réponse (`200 OK`, `Cache-Control: no-store`)
```json
{
  "potId": "00000000-0000-0000-0000-000000000300",
  "potVersion": 4,
  "transfers": [
    {
      "fromShareholderId": "00000000-0000-0000-0000-000000000202",
      "toShareholderId": "00000000-0000-0000-0000-000000000201",
      "amount": { "n": "5", "d": "3" }
    }
  ]
}
```
- **Allowlist stricte (`ReadDtos`)** : uniquement `potId`, `potVersion`, `transfers` (avec `fromShareholderId`, `toShareholderId`, `amount: {n, d}`). Aucun `userId`, `authorizedUserIds`, `attachedActiveUserIds`, `bindingToken` ni donnée interne.
- **Pot sans dette (ou sans Shareholder)** : `"transfers": []` avec `200 OK`.

#### Lecture SQL légère et snapshot unique (`ReadPot`)
- Exécution dans un **unique snapshot `REPEATABLE READ`** (`RecoveryReadContext`) géré par `ReadExecution`, partageant le même sémaphore `SQL_PERMITS` (2 par défaut) et la même deadline HTTP (5 s).
- **Optimisation d'accès** : utiliser `pots.readShareholders(pot, version, c)` (et non `pots.read(...)`) + `balances.read(pot, version, c)`. Cela évite de charger le manifeste des Expenses (jusqu'à 2 000+ entrées) et ne touche jamais `SubobjectVersion`, comme le fait déjà `ReadPot.balance(...)`.
- Vérifications d'intégrité identiques à `ReadPot.balance(...)` : `verifyBalanceKeys(balance, state.shareholders())`, `balance.potId().equals(pot)`, `balance.version() == version`.

#### Codes de statut HTTP
- `200 OK` : autorisé, version atteinte (si courant), `PotBalance` présent, calcul dans le budget de réponse.
- `400 INVALID_INPUT` : `potId` non canonique, `version < 1` ou overflow, `minVersion` invalide/négatif/dupliqué, query param inconnu (y compris `minVersion` sur la route historique), header `X-Pocoma-Binding-Token` absent/dupliqué/invalide, corps non vide sur `GET`. Refusé **avant toute requête SQL**.
- `401 INVALID_TOKEN` : JWT absent, expiré, mauvaise audience/issuer, claims requis manquants.
- `404 NOT_FOUND` : binding absent/inactif/non concordant, Pot absent de READ, version absente ou terminale (`deleted=true`), ou utilisateur non autorisé à la version contrôlée. Enveloppe identique à toute autre `404`.
- `503 UNAVAILABLE` : maintenance READ active, saturation permits HTTP/SQL, deadline dépassée, **ou (uniquement après autorisation prouvée)** `W < minVersion`, `PotBalance` non encore matérialisé, ou dépassement du budget de réponse (`fits(...)` faux ou dépassement `ReadTransport.OUTPUT_BYTES` = 4 Mio).

#### Limites de budget et mémoire
- Dans `ReadPot.fits(Object value)`, ajouter la branche `Settlement s` :
  - Coût fixe : `128` octets.
  - Par virement `t` : `160` octets (deux UUID canoniques de 36 caractères + clés JSON) + `budget.fraction(t.amount())` (`32 + 6 * (len(n) + len(d))`).
  - Si `budget.available == false` (dépassement de `limits.responseBudget()`, soit 16 Mo en config HTTP) → `Unavailable<>()` (`503`), **jamais de troncature silencieuse**.
- En aval, `ReadTransport.write(...)` applique sa borne physique segmentée `OUTPUT_BYTES = 4_194_304` (4 Mio) sans copie intermédiaire `toByteArray()`.

---

## 4. Conception détaillée — Évolution 2 : Clarification et correction de `minVersion` (`404` vs `503`)

### 4.1 Diagnostic des ambiguïtés et incohérences actuelles

L'analyse directe du code (`ReadPot.java`, `GetCurrentBinding.java`, `ReadController.java`), des spécifications (`SPEC-04 §10`, `SPEC-06 §4 & §9`, `SPEC-10 R01/A11`), des scripts (`scripts/local/public_api.py`, `scripts/bruno-playground/lib/workspace.js`) et de la doc publique (`L7_Local_Playground_Public_API.md`) montre que :

1. **L'implémentation de `ReadPot.current(...)` respecte déjà la priorité sécuritaire anti-oracle**, mais son comportement sur les cas transitoires post-commande est **contre-intuitif et insuffisamment spécifié** :
   - **Nouveau Pot (`CreatePot`, `V=1`)** : tant que `CurrentPot(P)` n'est pas matérialisé en READ, `pots.currentVersion(pot, c)` est vide → `NotFound` (**`404`**), et **non `503`**.
   - **Participant nouvellement rattaché (`AttachShareholderViaInvitation`, `V`)** : tant que `CurrentPot(P)` est encore à `W < V`, `PotVersion(P, W)` existe mais **ne contient pas encore l'utilisateur dans `authorizedUserIds`** → `state.isEmpty()` → `NotFound` (**`404`**), et **non `503`** !
   - **Utilisateur venant de faire `Registration`** : tant que `CurrentBinding` n'est pas matérialisé en READ, `user(eui, token, c)` est vide → `NotFound` (**`404`**), et **non `503`**, tant sur `/me/binding?minVersion=1` que sur `/pots/{potId}?minVersion=1`.
   - **Mutation par un acteur DÉJÀ autorisé à `W < V`** : `authorizedUserIds(W)` contient l'utilisateur → contrôle `W < minVersion` → `NotReady` (**`503`**).
2. **Pourquoi il ne faut PAS transformer ces `404` en `503`** :
   - Retourner `503` lorsque `CurrentPot` est absent ou lorsque l'appelant n'est pas dans `authorizedUserIds(W)` créerait un **oracle d'existence et de version** (un tiers non autorisé enverrait `minVersion=999999` et distinguerait un Pot existant en `503` d'un Pot inexistant en `404`, violant `SPEC-06 §4`, `SPEC-04 §10` et `SPEC-10 A11-H`).
   - Interroger WRITE synchroniquement pour vérifier les droits futurs violerait l'isolation fondamentale WRITE/READ (`SPEC-06 §1`, `HttpCompositionPostgresTest.readOnlyAuthorityAndNoWriteFallback`).
3. **Les lacunes concrètes à corriger** :
   - **Documentation publique (`L7_Local_Playground_Public_API.md`)** : le tableau des codes HTTP et la section polling ne disent pas explicitement qu'après `CreatePot` ou `AttachShareholderViaInvitation`, le polling sur `GET /pots/{id}?minVersion=V` (et `/settlement?minVersion=V`) peut recevoir **`404` de manière transitoire** (avant d'obtenir `503` puis `200`) et que le client doit traiter **`404` et `503` comme états transitoires retriables sous budget borné** après une commande `COMPLETED` (hors `DeletePot`).
   - **Spécifications normatives (`SPEC-04 §10`, `SPEC-06 §4`, `SPEC-10 A11`)** : le cas du **nouveau Pot** est mentionné (`A11-J`), mais le cas du **participant nouvellement rattaché (`AttachShareholderViaInvitation`) lorsque `CurrentPot` est à `W < V`** ne l'est pas explicitement.
   - **Code (`ReadPot.java`)** :
     - Clarifier l'ordre normatif des contrôles dans une méthode/helper partagée d'autorisation et de contrôle `minVersion` utilisée à la fois par `current(...)` et `settlementCurrent(...)` pour éviter toute divergence entre les deux endpoints.
     - **Optimisation propre dans `ReadPot.current(...)`** : lorsque `current < minVersion`, vérifier l'autorisation (et `deleted`) avant de charger les `SubobjectVersion` et `PotBalance` (déjà fait), et envisager `pots.readShareholders` si l'on veut éviter de charger le manifeste d'Expenses quand `version < minimum` (tout en conservant le contrôle `orphan CurrentPot` → `IllegalStateException` → `503`).
     - Vérifier que `minVersion` sur toutes les routes historiques (`/versions/{version}`, `/versions/{version}/balance`, `/versions/{version}/settlement`, `/versions/{version}/expenses/query`) reste strictement refusé en **`400`**.
   - **Couverture de tests (`ReadHttpContractTest`, `ReadPotTest`)** : ajouter explicitement les scénarios manquants pour verrouiller cette matrice de décision.

### 4.2 Matrice normative consolidée `minVersion` (`404` vs `503` vs `400` vs `200`)

Applicable de manière identique à `GET /api/v3/pots/{potId}?minVersion=V` et `GET /api/v3/pots/{potId}/settlement?minVersion=V` :

| # | Situation observée dans le snapshot READ | Code HTTP | Motif normatif |
|---|---|---|---|
| 1 | `minVersion` malformé, négatif, dupliqué, overflow, ou présent sur route `/versions/{V}` | **`400`** | Validation syntaxique avant SQL (`InvalidInput`). |
| 2 | JWT absent ou invalide | **`401`** | AuthN avant toute logique métier. |
| 3 | `CurrentBinding` absent (ex. `Registration` non encore projetée), inactif (`Unlink`), ou `bindingToken` non concordant | **`404`** | Opacité d'identité / non-divulgation. |
| 4 | `CurrentPot(P)` absent de READ (Pot inexistant **OU** `CreatePot` pas encore matérialisé) | **`404`** | Aucune autorisation démontrable en READ ; pas d'oracle d'existence (`A11-J`). Transitoire après `CreatePot COMPLETED`. |
| 5 | `CurrentPot(P) = W`, `PotVersion(P, W).deleted == true` (Pot supprimé à `D`) | **`404`** | Version terminale non consultable même avec `minVersion > D` (`A11-G`). |
| 6 | `CurrentPot(P) = W`, actif, mais `user ∉ authorizedUserIds(W)` (tiers non autorisé, participant détaché, **OU** participant nouvellement rattaché à `V > W` pas encore matérialisé) | **`404`** | Autorisation évaluée à `W` **avant** `minVersion` ; pas d'oracle de version (`A11-H`). Transitoire après `AttachShareholderViaInvitation COMPLETED`. |
| 7 | `CurrentPot(P) = W`, actif, `user ∈ authorizedUserIds(W)`, et **`W < minVersion`** | **`503`** | Autorisation prouvée à `W`, fraîcheur `minVersion` non encore atteinte (`R01-B`, `A11-I`). |
| 8 | `CurrentPot(P) = W >= minVersion`, actif, `user ∈ authorizedUserIds(W)`, mais `PotBalance(P, W)` (ou `SubobjectVersion` pour `/pots/{id}`) absent | **`503`** | Autorisation prouvée à `W`, dépendance de projection incomplète (`A11-I`). |
| 9 | Autorisé, `W >= minVersion`, dépendances complètes, mais dépassement budget/taille (`fits` ou `OUTPUT_BYTES`) ou panne technique / maintenance / saturation quota | **`503`** | Indisponibilité de ressource ou technique, jamais de réponse partielle. |
| 10 | Autorisé, `W >= minVersion`, dépendances complètes et dans le budget | **`200`** | Réponse complète cohérente à la version `W` (`potVersion = W`). |

**Alignement symétrique sur `GET /api/v3/me/binding?minVersion=V`** :
- EUI absente de `CurrentBinding` (y compris juste après `Registration`) → **`404`**.
- EUI présente à `euiVersion < minVersion` → **`503`**.
- EUI présente à `euiVersion >= minVersion` → **`200`**.

---

## 5. Risques, cas limites et compromis anticipés

| Risque / Cas limite | Impact | Mitigation prévue dans le plan |
|---|---|---|
| **Croissance de la taille des `BigInteger` lors des soustractions gloutonnes** | Sur des dépenses à dénominateurs premiers distincts, les dénominateurs des soldes et virements peuvent croître, risquant de dépasser le budget mémoire/réponse. | Calcul exact en `Fraction` (réduction par PGCD à chaque opération), contrôle `fits(settlement)` dans `ReadPot` avant de sortir du snapshot (`503` si hors budget), et tampon segmenté `ReadTransport.OUTPUT_BYTES` (4 Mio). |
| **Shareholders supprimés ou à solde nul (`0/1`)** | `PotBalance` conserve tous les Shareholders historiques, y compris supprimés avec solde `0/1`. Les inclure produirait des virements de montant nul invalides. | Filtrer strictement `balance.numerator().signum() != 0` dans `PotSettlementCalculator` et rejeter `amount <= 0` dans le constructeur de `Transfer`. |
| **Désynchronisation entre `PotVersion` et `PotBalance` (clé manquante ou vecteur déséquilibré)** | Un bug de projection produirait un calcul incohérent. | `PotBalance` garantit déjà la somme nulle à la construction ; `ReadPot` applique `verifyBalanceKeys(balance, shareholders)` et vérifie `potId`/`version` ; `PotSettlementCalculator` revalide la somme nulle et l'absence de résidu. |
| **Rétrocompatibilité des routes et tests de composition** | `HttpCompositionPostgresTest` et `MonolithHttpCompositionPostgresTest` vérifient un ensemble fermé de 10 routes `/api/v3/...`. | Mettre à jour les deux tests à 12 routes et vérifier la non-régression de `ReadDtos.Pot` (aucun champ ajouté sur `/pots/{potId}`). |
| **Fausse interprétation du `404` côté client / BFF** | Un client qui abandonne immédiatement sur `404` après `CreatePot` ou `AttachShareholderViaInvitation` échouerait sur retard de projection READ. | Documenter explicitement la matrice `404`/`503` et la règle de polling borné dans `L7_Local_Playground_Public_API.md`, `SPEC-04`, `SPEC-06` et `SPEC-10` ; vérifier que `public_api.py` et `workspace.js` restent cohérents. |
| **Violation accidentelle des règles ArchUnit (`L7ReactorArchitectureTest`, `HexagonalArchitectureTest`)** | Échec du gate d'architecture si une dépendance interdite ou un cycle de package dans `domain.pot` est introduit. | Placer `PotSettlementCalculator` directement dans `com.kartaguez.pocoma.domain.pot` (comme `PotBalanceCalculator`), ne modifier aucun `pom.xml` ni aucune migration SQL. |
| **Sous-optimalité du nombre de virements (glouton vs NP-difficile)** | Sur certains jeux de soldes présentant des sous-ensembles qui s'annulent exactement (ex. `{-5, +5, -3, +3}` vs `{-6, +4, +2, -3, +3}`), le glouton peut produire 1 ou 2 virements de plus que l'optimum théorique. | Compromis assumé et documenté : complexité garantie $O(k \log k)$, borne stricte $\le k - 1$ virements, déterminisme total et protection contre les attaques CPU en lecture HTTP synchrone. (Note : les égalités exactes au sommet des deux files sont naturellement appariées en 1 virement.) |

---

## 6. Plan de tests détaillé

### 6.1 Tests unitaires domaine (`domain-pot` — `PotSettlementCalculatorTest`)
- **Cas triviaux** : map vide → `[]` ; tous soldes `0/1` → `[]` ; 2 Shareholders (`+5/3`, `-5/3`) → 1 virement exact `5/3`.
- **Conservation exacte** : pour des profils variés (3, 20, 100 Shareholders avec fractions irréductibles et `BigInteger` > 64 bits), vérifier qu'en appliquant tous les virements, chaque Shareholder retrouve exactement son solde initial (`sum(in) - sum(out) == balance`), que chaque montant est `> 0`, `from != to`, et `transfers.size() <= nonZeroCount - 1`.
- **Déterminisme et invariance par permutation** : mélanger l'ordre d'insertion des entrées dans la `Map` (plusieurs seeds) → liste de `Transfer` strictement identique.
- **Tie-breakers** : soldes égaux entre plusieurs débiteurs et plusieurs créanciers → vérification de l'ordre UUID non signé croissant.
- **Shareholders supprimés / soldes nuls** : présence de plusieurs `0/1` mélangés aux soldes non nuls → absents des virements.
- **Entrées invalides** : vecteur non équilibré (`sum != 0`), valeur `null`, clé `null`, `from.equals(to)`, montant `<= 0` → `IllegalArgumentException` / `NullPointerException`.

### 6.2 Tests unitaires moteur READ (`engine-read-pot` — `ReadPotTest`, `engine-read-execution` — `ReadExecutionTest`)
- `ReadPotTest` :
  - `settlementCurrent` et `settlementAt` : `Available` avec virements exacts, `NotFound` sur binding invalide / Pot absent / Pot supprimé / utilisateur non autorisé, `NotReady` sur `W < minVersion` (autorisé) ou `PotBalance` manquant, `Unavailable` si budget `ReadLimits.responseBudget()` dépassé.
  - Matrice `minVersion` complète sur `current` et `settlementCurrent` :
    - Nouveau Pot absent de READ (`minVersion=1`) → `NotFound`.
    - Participant nouvellement rattaché (`CurrentPot=1` sans l'utilisateur, `minVersion=2`) → `NotFound`.
    - Participant déjà autorisé (`CurrentPot=1` avec l'utilisateur, `minVersion=2`) → `NotReady`.
    - Participant détaché à `CurrentPot=2` (`minVersion=3`) → `NotFound`.
    - Pot supprimé à `CurrentPot=3` (`minVersion=4`) → `NotFound`.
- `ReadExecutionTest` :
  - `settlementCurrent` / `settlementAt` : entrées invalides (`minVersion < 0`, `version < 1`, token vide) rejetées avant acquisition du quota et sans ouvrir de snapshot ; quota partagé respecté ; erreur technique libère le quota et retourne `Unavailable`.

### 6.3 Tests unitaires transport (`supra-web-read` — `ReadTransportUnitTest`)
- `ReadTransport.classify("/api/v3/pots/{id}/settlement")` → `"settlement_current"`.
- `ReadTransport.classify("/api/v3/pots/{id}/versions/3/settlement")` → `"settlement_version"`.

### 6.4 Tests d'intégration HTTP + PostgreSQL (`runtime-web-read` & `runtime-monolith`)
- `ReadHttpContractTest` :
  - **Settlement nominal courant et historique** : `GET /pots/{potId}/settlement`, `GET /pots/{potId}/settlement?minVersion=1`, `GET /pots/{potId}/versions/1/settlement` → `200`, `Cache-Control: no-store`, allowlist exacte des champs JSON (`potId`, `potVersion`, `transfers`), rationnels exacts (`{"n":"...","d":"..."}` y compris > 64 bits), aucun secret/userId dans le corps ni les logs.
  - **Accès historique après perte de droits ou suppression** : `V < D` autorisé à `V` → `200` ; `D` terminal → `404` ; courant après `DeletePot` → `404`.
  - **Validation stricte `400`** : `?minVersion=1` sur `/versions/1/settlement` → `400` (0 requête SQL) ; `minVersion=-1`, `version=0`, `potId` non canonique → `400`.
  - **Opacité et matrice `minVersion` (`404` vs `503`)** sur `/pots/{potId}` et `/pots/{potId}/settlement` :
    - Nouveau Pot non matérialisé (`minVersion=1`) → `404` (corps identique à un Pot inexistant).
    - Participant `other` nouvellement rattaché à `V=2` alors que `CurrentPot=1` (`authorizedUserIds={OWNER}`) : appel avec `minVersion=2` → **`404`** (corps identique à un Pot inexistant) ; après matérialisation de `PotVersion@2` sans `PotBalance@2` → **`503`** ; après matérialisation de `PotBalance@2` → **`200`** ; ensuite appel avec `minVersion=3` → **`503`**.
    - Tiers non autorisé avec `minVersion=9223372036854775807` → **`404`**.
    - Vérification des compteurs Micrometer `pocoma.v3.read.http.duration` pour `endpoint=settlement_current` et `endpoint=settlement_version`.
- `HttpCompositionPostgresTest` & `MonolithHttpCompositionPostgresTest` :
  - Mise à jour de `expectedRoutes` (12 routes).

---

## 7. Stratégie de vérification Maven (conforme à `docs/testing/Reactor_Verification_Policy.md`)

### Déclaration normative du périmètre de vérification (`§3` et `§29`)

```text
Verification scope
Expected production impact:
- domain-pot (PotSettlementCalculator)
- contract-read-query (ReadPotResult, PotRead, SnapshotRead)
- engine-read-pot (ReadPot)
- engine-read-execution (ReadExecution)
- compose-web-read-postgres (ReadFacadeComposition)
- supra-web-read (ReadController, ReadDtos, ReadTransport)
- docs/v3/ (SPEC-04, SPEC-06, SPEC-10, L7_Local_Playground_Public_API)

Primary slice:
- WEB

Secondary slices:
- Monolith composition gate (runtime-monolith) pour la mise à jour du registre des routes dans MonolithHttpCompositionPostgresTest

Forbidden production impact:
- COMMAND (engine-write-pot, engine-write-identity, engine-admit-*, supra-web-write, runtime-worker-process)
- PROJECTION (engine-materialize-*, runtime-worker-materialize)
- FOUNDATION (infra-tx-spring)
- infra-postgres-write, infra-postgres-read, infra-postgres-write-source-read (aucune migration SQL)
- pom.xml (aucune modification du graphe Maven)

Required local proof:
- Depuis app/ :
  1. Boucle rapide unitaire (FAST) :
     ./mvnw -pl domain-pot,engine-read-pot,engine-read-execution,supra-web-read -am test
  2. Slice canonique primaire (WEB, sans filtre) :
     ./mvnw -pl runtime-web-write,runtime-web-read -am test
  3. Vérification composition Monolith (route registry) :
     ./mvnw -pl runtime-monolith -Dtest=MonolithHttpCompositionPostgresTest test
     (ou gate monolith complet si clôture de lot : ./mvnw -pl runtime-monolith -am test)

Global architecture gate:
- NOT REQUIRED pour l'itération locale (§17.2 : aucune modification de pom.xml ni de frontière de couche)
- RECOMMENDED en clôture de lot :
  ./mvnw -pl architecture-tests -am test
  (prouve la pureté de PotSettlementCalculator dans domain-pot, l'absence de fuite dans supra-web-read, et l'intégrité des 43 modules / 187 arêtes / 64 migrations SQL)

Full reactor:
- NOT REQUIRED (§19 : impact strictement borné à la chaîne READ + domaine pur ; réserver ./mvnw test à la clôture de Wave / intégration main)

Database verification:
- NONE (aucune migration ni changement de schéma ; schéma READ courant exercé via Testcontainers PostgreSQL dans runtime-web-read et runtime-monolith)

Next mandatory global gate:
- Intégration sur main / clôture de Wave (FULL REACTOR + architecture-tests)

Escalation conditions:
- Toute nécessité de modifier un pom.xml, d'ajouter une dépendance inter-modules, d'introduire une migration SQL ou de toucher un module COMMAND/PROJECTION impose d'arrêter l'implémentation, de réviser ce périmètre et d'exécuter ./mvnw -pl architecture-tests -am test (et les slices COMMAND/PROJECTION concernés).
```

### Ordre d'exécution recommandé pour l'agent de codage
1. **Étape 1 (Domaine pur)** : implémenter `PotSettlementCalculator` et `PotSettlementCalculatorTest` dans `domain-pot` → `./mvnw -pl domain-pot test`.
2. **Étape 2 (Contrats + Moteur READ)** : mettre à jour `contract-read-query`, `engine-read-pot`, `engine-read-execution`, `compose-web-read-postgres` + `ReadPotTest` + `ReadExecutionTest` → `./mvnw -pl domain-pot,engine-read-pot,engine-read-execution -am test`.
3. **Étape 3 (Supra HTTP + Composition)** : mettre à jour `supra-web-read` (`ReadDtos`, `ReadController`, `ReadTransport`, `ReadTransportUnitTest`) → `./mvnw -pl supra-web-read -am test`.
4. **Étape 4 (Tests d'intégration PostgreSQL + Documentation)** : mettre à jour `ReadHttpContractTest`, `HttpCompositionPostgresTest`, `MonolithHttpCompositionPostgresTest` et les 4 fichiers `docs/v3/*.md`.
5. **Étape 5 (Preuve canonique)** : exécuter depuis `app/` :
   - `./mvnw -pl runtime-web-write,runtime-web-read -am test`
   - `./mvnw -pl runtime-monolith -Dtest=MonolithHttpCompositionPostgresTest test`
   - (Optionnel / clôture de lot) `./mvnw -pl architecture-tests -am test`
6. **Rapport final obligatoire** (conformément à `AGENTS.md` et `Reactor_Verification_Policy.md §30`) : déclarer les slices, les commandes effectivement exécutées, tout franchissement de frontière inattendu (`NONE`), le statut du gate architecture et du full reactor.
