# Plan d'implémentation — Propositions de remboursement & Clarification `minVersion` (`404` vs `503`)

> **Contexte et ancrage SRM** : Plan conçu à partir du modèle SRM `pocoma-v3-srm-1-2` (`schemaVersion: 1.2.0`, fraîcheur vérifiée `EXACT_MATCH` sur Git `f52ac322e1cb28ccb6eadf6d0340508d9a597c4e`), des directives `POCOMA_EVOLUTION_GUIDELINES.md` et de la vérification directe des signatures Java et des spécifications du dépôt `/Users/julien.guezennec/Dev/projects/pocoma`.

---

## 1. Synthèse exécutive et diagnostic SRM

Ce plan couvre deux évolutions conjointes strictement cantonnées au périmètre **domaine pur + façade HTTP READ** (zéro modification de `pocoma_write`, zéro migration SQL Flyway, zéro modification du graphe de dépendances Maven entre les 43 modules) :

1. **Propositions de remboursement (*Settlement Proposals*)** :
   - **Constat SRM** : comble le résidu fonctionnel critique `FND-missing-reimbursement-proposals-and-settlements` (`HIGH`) et fait passer `GRT-reimbursement-proposal-conformance` / `CAP-compute-reimbursement-proposals` / `REP-reimbursement-settlement-proposal` du statut `UNKNOWN`/`REFUTED` à une implémentation vérifiée.
   - **Choix structurant** : fait évoluer `ADR-positions-only-no-settlement-engine` **sans créer de nouvelle projection persistée ni de moteur d'arrondi monétaire**. Les propositions de virements sont **dérivées à la volée côté READ** à partir de `PotBalance(P, V)` dans le même snapshot `REPEATABLE_READ`, en arithmétique rationnelle exacte (`Fraction(BigInteger, BigInteger)`), via un algorithme glouton déterministe en $O(N \log N)$ garantissant au plus $N - 1$ transferts.
   - **Exposition HTTP** : deux nouvelles routes dédiées sous `/api/v3` (`GET /api/v3/pots/{potId}/settlement-proposals?minVersion=V` et `GET /api/v3/pots/{potId}/versions/{version}/settlement-proposals`), préservant intégralement la rétrocompatibilité des DTO existants et le budget mémoire de `GET /pots/{potId}`.

2. **Clarification et alignement de la sémantique `minVersion` (`404` vs `503`)** :
   - **Constats SRM** :
     - `FND-t3-contradiction-minversion-503-vs-404` (`MEDIUM`) : contradiction documentaire active entre `SPEC-04` §107 / `SPEC-06` §§79,81 + `ReadPot.java:71-74` (qui renvoient **`503`** pour un lecteur déjà autorisé à `W < minVersion` ou en cas de dépendance `PotBalance`/`SubobjectVersion` manquante) et `docs/guides/queries.md:20,67` / `docs/reference/api.md:40` (qui affirment que `minVersion` non atteinte renvoie `404`).
     - `FND-cross-projection-404-on-new-pot-or-newly-joined-member` (`HIGH`), `SCN-cross-projection-404-race` et *defeater* `CE-01` : après `CommandResult(COMPLETED, resultingPotVersion=V)` (matérialisé par `critical-read-worker`), un appel immédiat à `GET /pots/{potId}?minVersion=V` renvoie **`404`** si le Pot est nouveau (`V=1`, absent de `read_current_pot`) ou si le participant vient d'être rattaché à `V` alors que `read_current_pot` est encore à `W < V`, mais **`503`** si le participant était déjà autorisé à `W < V`.
   - **Décision architecturale** : **conserver strictement l'ordre fail-closed `404` avant `503`** lorsque l'autorisation READ n'est pas encore prouvable (exigé par `GRT-opaque-404-non-disclosure-and-secret-confidentiality`, `CNV-opaque-404-and-pre-semaphore-validation`, `SPEC-06` §§81,152 et `ADR-cqrs-five-runtimes-async-split`), mutualiser ce contrôle exact dans `ReadPot` entre `current` et `currentSettlementProposals`, ajouter les tests contractuels `CE-01` manquants, et aligner intégralement la documentation publique (`queries.md`, `api.md`, `L7_Local_Playground_Public_API.md`) sur la matrice `404`/`503` et le contrat de polling client.

---

## 2. Déclaration du périmètre de vérification (Normative — `Reactor_Verification_Policy.md` §3 & §29)

Conformément à `AGENTS.md` et `docs/testing/Reactor_Verification_Policy.md`, la déclaration ci-dessous doit figurer avant toute écriture de code :

```text
## Verification scope
Expected production impact:
- app/domain-pot (algorithme pur SettlementProposalCalculator + SettlementTransfer)
- app/contract-read-query (ReadPotResult, PotRead.Queries, SnapshotRead)
- app/engine-read-pot (ReadPot : calcul dérivé, budget mémoire fits(), factorisation contrôle minVersion)
- app/engine-read-execution (ReadExecution : délégation sous quota SQL et deadline 5s)
- app/compose-web-read-postgres (ReadFacadeComposition.SnapshotReader)
- app/supra-web-read (ReadDtos, ReadController, ReadTransport.classifyPotUri)
- docs/guides/queries.md, docs/reference/api.md, docs/v3/L7_Local_Playground_Public_API.md
Primary slice:
- WEB (./mvnw -pl runtime-web-write,runtime-web-read -am test)
Secondary slices:
- NONE
Forbidden production impact:
- COMMAND (runtime-worker-process, engine-write-*, infra-postgres-write)
- PROJECTION (runtime-worker-materialize, engine-materialize-*, infra-postgres-read)
- FOUNDATION (infra-tx-spring)
- Tous les fichiers pom.xml (aucun changement de graphe de dépendances Maven)
- Toutes les migrations SQL Flyway et scripts de privilèges SQL (grant-*.sql)
Required local proof:
- Tests unitaires rapides domain-pot, engine-read-pot, engine-read-execution, supra-web-read
- Tranche canonique WEB complète : cd app && ./mvnw -pl runtime-web-write,runtime-web-read -am test
Global architecture gate:
- NOT REQUIRED (aucun changement de dépendance Maven ni de frontière entre modules ; domain-pot est déjà dépendance directe de contract-read-query, engine-read-pot et supra-web-read)
Full reactor:
- NOT REQUIRED (étape locale bornée à la tranche WEB ; différé à la porte d'intégration/Wave)
Database verification:
- NONE (zéro modification de schéma SQL WRITE ou READ)
Next mandatory global gate:
- Wave/Integration gate (FULL + architecture-tests avant intégration sur main si cumul de lots)
Escalation conditions:
- Si une modification d'un pom.xml ou d'une dépendance inter-modules devenait nécessaire -> lancer ./mvnw -pl architecture-tests -am test
- Si une classe d'infra-postgres-read ou de runtime-worker-materialize devait être modifiée -> ajouter PROJECTION et réviser le périmètre avant de continuer
```

---

## 3. Modules Maven et classes exactes à créer / modifier

Respect strict de `CNV-acyclic-43-module-boundaries` (`Domain -> Contract -> Port -> Engine -> Supra -> Compose -> Runtime`) et `CNV-no-spring-component-scan-explicit-compose` (aucune annotation `@Service`/`@Component` dans `domain-*` ou `engine-*`).

> **Vérification du graphe Maven** : `app/contract-read-query/pom.xml`, `app/engine-read-pot/pom.xml` et `app/supra-web-read/pom.xml` déclarent déjà `pocoma-domain-pot` en dépendance directe. **Zéro fichier `pom.xml` à modifier.**

| Module Maven | Fichier / Classe | Action | Responsabilité exacte |
| :--- | :--- | :--- | :--- |
| `app/domain-pot` | `com.kartaguez.pocoma.domain.pot.SettlementTransfer` | **Créer** | Record immuable pur `(ShareholderId payerId, ShareholderId payeeId, Fraction amount)` avec invariants : non-null, `!payerId.equals(payeeId)`, `amount.numerator().signum() > 0`. |
| `app/domain-pot` | `com.kartaguez.pocoma.domain.pot.SettlementProposalCalculator` | **Créer** | Calculateur pur déterministe (`public static List<SettlementTransfer> propose(Map<ShareholderId, Fraction> balances)` et surcharge `propose(PotBalanceCalculator.Balances)`). Vérifie `sum == Fraction.ZERO`, exécute l'appariement glouton max-heap, vérifie la conservation algébrique. |
| `app/contract-read-query` | `com.kartaguez.pocoma.contract.readquery.ReadPotResult` | **Modifier** | Ajouter les records publics `SettlementTransfer(UUID payerId, UUID payeeId, Fraction amount)` et `SettlementProposal(UUID potId, List<SettlementTransfer> transfers)` (copie défensive immuable, zéro `PocomaUserId`). |
| `app/contract-read-query` | `com.kartaguez.pocoma.contract.readquery.PotRead` | **Modifier** | Ajouter à `PotRead.Queries` : `ReadPotResult<SettlementProposal> currentSettlementProposals(ExternalIdentity eui, String token, UUID id, long minimum)` et `ReadPotResult<SettlementProposal> settlementProposalsAt(ExternalIdentity eui, String token, UUID id, long version)`. |
| `app/contract-read-query` | `com.kartaguez.pocoma.contract.readquery.SnapshotRead` | **Modifier** | Ajouter les deux méthodes correspondantes prenant `RecoveryReadContext context`. |
| `app/engine-read-pot` | `com.kartaguez.pocoma.engine.read.pot.ReadPot` | **Modifier** | 1. Factoriser la résolution/autorisation d'une version courante avec `minVersion` (`resolveAuthorizedCurrent`) pour garantir une sémantique `404`/`503` identique entre `current` et `currentSettlementProposals`.<br>2. Ajouter `currentSettlementProposals(...)` et `settlementProposalsAt(...)` dans le même snapshot `REPEATABLE_READ`, avec `verifyBalanceKeys(...)` et appel à `SettlementProposalCalculator.propose(...)`.<br>3. Étendre `fits(Object)` / `Budget` pour facturer `SettlementProposal`. |
| `app/engine-read-execution` | `com.kartaguez.pocoma.engine.read.execution.ReadExecution` | **Modifier** | Implémenter `currentSettlementProposals` et `settlementProposalsAt` avec validation pré-sémaphore (`hasValidPotRequest`, `minimum < 0`, `version < 1`), acquisition du sémaphore SQL `quota`, deadline HTTP 5 s et métriques `ReadObservation` (`"settlement_proposals_current"`, `"settlement_proposals_at"`). |
| `app/compose-web-read-postgres` | `com.kartaguez.pocoma.compose.web.read.ReadFacadeComposition` | **Modifier** | Implémenter les deux nouvelles méthodes dans `SnapshotReader` en déléguant à `pot.currentSettlementProposals(...)` et `pot.settlementProposalsAt(...)`. (Aucun nouveau bean Spring nécessaire : `ReadHttpConfiguration` câble déjà `ReadFacadeComposition.Services` qui implémente `PotRead.Queries`.) |
| `app/supra-web-read` | `com.kartaguez.pocoma.supra.web.read.ReadDtos` | **Modifier** | Ajouter `SettlementTransfer(UUID payerId, UUID payeeId, Rational amount)`, `SettlementProposal(UUID potId, long potVersion, List<SettlementTransfer> transfers)` et le mapper statique `settlementProposal(ReadPotResult.SettlementProposal value, long version)`. |
| `app/supra-web-read` | `com.kartaguez.pocoma.supra.web.read.ReadController` | **Modifier** | Exposer `@GetMapping("/pots/{potId}/settlement-proposals")` (avec `query(request, "minVersion")`) et `@GetMapping("/pots/{potId}/versions/{version}/settlement-proposals")` (avec `query(request)`). |
| `app/supra-web-read` | `com.kartaguez.pocoma.supra.web.read.ReadTransport` | **Modifier** | Étendre `classifyPotUri(String uri)` pour classifier `/settlement-proposals` (`"settlement_proposals_version"` si `uri.contains("/versions/")`, sinon `"settlement_proposals_current"`). |
| `docs/` | `docs/guides/queries.md`, `docs/reference/api.md`, `docs/v3/L7_Local_Playground_Public_API.md` | **Modifier** | Aligner la documentation sur la matrice exacte `404` vs `503` pour `minVersion` (résolution de `FND-t3-contradiction-minversion-503-vs-404`), documenter le polling client tolérant `404` et `503` (`CE-01`), et documenter les deux endpoints `settlement-proposals`. |

---

## 4. Évolution 1 — Propositions de remboursement (Settlement Proposals)

### 4.1 Choix numériques et domaine pur (`CNV-exact-rational-no-floats`, `GRT-exact-rational-zero-sum-balance`)

- **Arithmétique exclusivement rationnelle** : tous les calculs utilisent `com.kartaguez.pocoma.domain.pot.value.Fraction` (`BigInteger` canonique irréductible). Interdiction stricte de `float`, `double`, `BigDecimal` (en calcul) ou `long`.
- **Absence d'arrondi monétaire au centime** : aucune devise n'étant modélisée en V3 (`FND-knowledge-gaps-retention-revocation-and-quarantine-ops`), les montants proposés restent des fractions exactes strictement positives (`{"n":"10","d":"3"}`), préservant l'invariant de somme nulle sans perte de précision ni règle d'arrondi arbitraire.
- **Granularité `ShareholderId`** : conformément à la limite documentée de `GRT-exact-rational-zero-sum-balance` et à `CNV-opaque-404-and-pre-semaphore-validation`, les propositions sont calculées **par `ShareholderId`** (jamais consolidées par `PocomaUserId`). Un `Shareholder` supprimé à la version `V` a toujours un solde canonique `0/1` dans `PotBalance` et n'apparaît donc jamais dans les transferts.

### 4.2 Algorithme de calcul déterministe (`SettlementProposalCalculator`)

1. **Validation des préconditions** :
   - `balances != null`, aucune clé ni valeur `null`.
   - Vérification de l'invariant de somme nulle exacte : $\sum_{s} b(s) = 0/1$. En cas de violation, lever `IllegalArgumentException("Unbalanced vector")` (cohérent avec `PotBalance`).
2. **Partition débiteurs / créanciers** :
   - Pour chaque entrée `(shareholderId, balance)` :
     - Si `balance.numerator().signum() < 0` : ajouter `(shareholderId, Fraction.ZERO.subtract(balance))` au tas max `debtors`.
     - Si `balance.numerator().signum() > 0` : ajouter `(shareholderId, balance)` au tas max `creditors`.
     - Si `balance.numerator().signum() == 0` : ignorer.
   - Si `debtors` et `creditors` sont vides (tous les soldes sont `0/1`, ex. Pot sans dépenses ou dépenses équilibrées) : retourner `List.of()`.
3. **Ordonnancement canonique total (`CNV-deterministic-canonical-ordering`)** :
   - Les deux `PriorityQueue<Entry>` (où `record Entry(ShareholderId id, Fraction amount)`) utilisent le comparateur total déterministe :
     ```java
     Comparator<Entry> ORDER = Comparator
         .comparing(Entry::amount, Comparator.reverseOrder())
         .thenComparing(e -> e.id().value().toString());
     ```
   - *Note de cohérence* : pour des UUID RFC 4122 canoniques en minuscules, `UUID::toString` lexicographique est identique à l'ordre utilisé par `PotBalanceCalculator.Balances` et à `SubobjectKey.compareUuid` (comparaison non signée MSB/LSB), sans introduire de dépendance de `domain-pot` vers `domain-projection`.
4. **Boucle gloutonne *Largest-Debtor-to-Largest-Creditor*** :
   - Tant que `!debtors.isEmpty() && !creditors.isEmpty()` :
     - Extraire `debtor = debtors.poll()` et `creditor = creditors.poll()`.
     - `transferAmount = debtor.amount().compareTo(creditor.amount()) <= 0 ? debtor.amount() : creditor.amount()`.
     - Ajouter `new SettlementTransfer(debtor.id(), creditor.id(), transferAmount)`.
     - `debtRemainder = debtor.amount().subtract(transferAmount)` ; si `> 0`, réinsérer `(debtor.id(), debtRemainder)` dans `debtors`.
     - `creditRemainder = creditor.amount().subtract(transferAmount)` ; si `> 0`, réinsérer `(creditor.id(), creditRemainder)` dans `creditors`.
   - Assertion défensive de fin de boucle : `debtors.isEmpty() && creditors.isEmpty()` (garanti par $\sum b(s) = 0/1$).
5. **Tri canonique final de la sortie (`CNV-deterministic-canonical-ordering`)** :
   - Trier la liste finale par `payerId.value().toString()`, puis `payeeId.value().toString()`, et retourner une liste immuable (`List.copyOf`).
6. **Propriétés prouvées et compromis assumé** :
   - **Complexité** : temps $O(N \log N)$ (comparaisons de `Fraction`), espace $O(N)$.
   - **Borne sur la cardinalité** : à chaque itération, au moins un débiteur ou un créancier est définitivement soldé, donc **au plus $k - 1 \le N - 1$ transferts** (où $k$ est le nombre de participants à solde non nul).
   - **Conformité algébrique exacte (`GRT-reimbursement-proposal-conformance`)** : pour tout `ShareholderId` $s$, $\sum_{t.\text{payeeId}=s} t.\text{amount} - \sum_{t.\text{payerId}=s} t.\text{amount} = b(s)$ exactement en `Fraction`.
   - **Compromis assumé (glouton vs minimum global)** : la minimisation absolue du nombre de virements (*subset-sum partition*) est NP-complète (temps exponentiel en $N$, inacceptable dans `http-read` avec deadline 5 s sur un Grand Pot à 100 participants). Le glouton max-heap est $O(N \log N)$, strictement borné à $N - 1$, et 100 % déterministe.

### 4.3 Exécution READ mono-snapshot et budget mémoire (`CNV-pure-jdbc-explicit-transactions-no-jpa`, `CNV-bounded-read-response-budget-and-memory`)

Dans `ReadPot.java` :
- **`currentSettlementProposals(eui, token, pot, minVersion, c)`** :
  1. Validation pré-requête (`!input(eui, token, pot) || minVersion < 0` → `InvalidInput`).
  2. Résolution de `user(eui, token, c)` → si vide, `NotFound`.
  3. Résolution de `pots.currentVersion(pot, c)` → si vide, `NotFound`.
  4. Lecture de `PotVersion` (ou `readShareholders(pot, version, c)` — attention : `readShareholders` doit permettre de détecter `orphan CurrentPot` si `currentPointer && root.isEmpty()`, donc lancer `IllegalStateException("orphan CurrentPot")` comme dans `main`, sans fallback silencieux — `CNV-two-tier-sql-fencing-and-no-silent-fallback`).
  5. Filtrage `!v.deleted() && v.authorizedUserIds().contains(user)` → si vide, `NotFound`.
  6. Test `if (version < minVersion) return new NotReady<>()`.
  7. Lecture de `balances.read(pot, version, c)` → si vide, `NotReady`.
  8. Vérification d'intégrité `balance.potId().equals(pot) && balance.version() == version` (sinon `IllegalStateException("foreign Balance")`) et `verifyBalanceKeys(balance.get(), state.shareholders())`.
  9. Calcul pur `SettlementProposalCalculator.propose(toDomainMap(balance.get().values()))` et conversion vers `ReadPotResult.SettlementProposal`.
  10. Contrôle de budget `fits(proposal)` → `Available<>(proposal, version)` sinon `Unavailable<>()`.
- **`settlementProposalsAt(eui, token, pot, version, c)`** :
  - Même flux exact que `ReadPot.balance(eui, token, pot, version, c)` (`pots.readShareholders(pot, version, c)`, autorisation **à la version demandée `version`**, `!deleted()`, `balances.read(pot, version, c)`, `verifyBalanceKeys`, calcul pur, `fits(proposal)`).
- **Extension de `ReadPot.fits(Object)`** :
  ```java
  else if (value instanceof SettlementProposal sp) {
      budget.take(128);
      for (var transfer : sp.transfers()) {
          budget.take(128); // payerId + payeeId + clés JSON
          budget.fraction(transfer.amount());
      }
  }
  ```
  En complément, `ReadTransport.write` applique le plafond physique `OUTPUT_BYTES = 4_194_304` octets (4 MiB) avec repli `503`.

### 4.4 Contrat HTTP (`supra-web-read`)

| Méthode & Route | Paramètres / En-têtes | Réponse `200 OK` (`Cache-Control: no-store`) | Erreurs |
| :--- | :--- | :--- | :--- |
| `GET /api/v3/pots/{potId}/settlement-proposals` | `Authorization: Bearer <jwt>`, `X-Pocoma-Binding-Token: <token>`, query optionnelle `minVersion` (`0`..`Long.MAX_VALUE`, défaut `0`) | `{"potId":"<UUID>","potVersion":W,"transfers":[{"payerId":"<UUID>","payeeId":"<UUID>","amount":{"n":"...","d":"..."}}]}` | `400`, `401`, `404` (opaque), `503` |
| `GET /api/v3/pots/{potId}/versions/{version}/settlement-proposals` | `Authorization: Bearer <jwt>`, `X-Pocoma-Binding-Token: <token>`, `version >= 1`, aucune query autorisée | `{"potId":"<UUID>","potVersion":V,"transfers":[...]}` | `400`, `401`, `404` (opaque), `503` |

- **Opacité et non-divulgation (`CNV-opaque-404-and-pre-semaphore-validation`)** :
  - Validation JWT + format UUID + `minVersion` + en-tête `X-Pocoma-Binding-Token` **avant** acquisition du sémaphore SQL `ReadExecution.quota` (et validation URI/méthode/body avant `ReadTransport.capacity`).
  - Corps d'erreur `404` octet-près uniforme (`<= 1024` octets, `Cache-Control: no-store`).
  - Zéro `PocomaUserId` dans le JSON (`payerId` et `payeeId` sont des `ShareholderId`).

---

## 5. Évolution 2 — Clarification et correction de la sémantique `minVersion` (`404` vs `503`)

### 5.1 Analyse causale de l'ambiguïté (`FND-t3-contradiction-minversion-503-vs-404` & `CE-01`)

Le code existant (`ReadPot.java:43-78`), les spécifications normatives (`SPEC-04` §107, `SPEC-06` §§79,81) et `ReadHttpContractTest#minimumAndReadDependencies` sont **alignés entre eux**, mais :
1. `docs/guides/queries.md:20,67` et `docs/reference/api.md:40` **contredisent** le code et `SPEC-04`/`SPEC-06` en affirmant que `minVersion` non atteinte renvoie toujours `404`.
2. L'architecture T1A (`ADR-cqrs-five-runtimes-async-split`) sépare `critical-read-worker` (qui matérialise `CommandResult`) et `pot-read-worker` (qui matérialise `PotVersion`/`PotBalance`). En conséquence (`SCN-cross-projection-404-race`, *defeater* `CE-01`), juste après `CommandResult(COMPLETED, resultingPotVersion=V)`, l'état de `read_current_pot` dans `pocoma_read` peut accuser un retard :
   - Pour un **nouveau Pot (`V=1`, `CreatePot`)** : aucune ligne n'existe dans `read_current_pot`.
   - Pour un **participant nouvellement rattaché à `V`** (`AttachShareholderViaInvitation` ou `AddShareholders` `SELF`) : `read_current_pot` existe à `W < V`, mais l'utilisateur ne figure pas encore dans `authorizedUserIds` de `PotVersion(W)`.
   - Pour un **participant déjà autorisé à `W < V`** (ex. après `CreateExpense`, `UpdatePotDetails`) : l'utilisateur est déjà présent dans `authorizedUserIds` de `PotVersion(W)`.

### 5.2 Décision architecturale : pourquoi préserver `404` sans preuve READ d'autorisation

**Alternative rejetée** : renvoyer `503` sur `V=1` ou pour un nouvel actionnaire en interrogeant `pocoma_write`, `read_command_result` ou `read_availability_*` (`FND-orphan-sql-link-proposal-and-unused-read-availability-on-http-read`).
- Interroger `pocoma_write` viole `GRT-database-privilege-and-runtime-isolation`, `ADR-cqrs-five-runtimes-async-split` et `SPEC-06` §81.
- Interroger `read_availability_*` n'est pas autorisé par `grant-l7-http-read.sql` et cette table ne porte aucune preuve d'autorisation par utilisateur : renvoyer `503` sur retard global ou sur `potId` absent créerait un **oracle d'existence** violant `GRT-opaque-404-non-disclosure-and-secret-confidentiality` (`SEC-01`) et `CNV-opaque-404-and-pre-semaphore-validation`.
- Interroger `read_command_result` couplerait `ReadPot` aux résultats par `requestId`/`requesterEui` (sans index par `(potId, userId)` ni prise en compte d'une suppression `DeletePot` ou révocation ultérieure) et rouvrirait les choix `401/404/503` explicitement clos par `SPEC-06` §152.

**Décision retenue (normative et fail-closed)** :
- **Maintenir strictement l'ordre de vérification `Auth/Binding -> Existence Pot READ -> Autorisation à W (et !deleted) -> minVersion -> Dépendances`** dans `ReadPot` pour **toutes** les routes courantes (`GET /pots/{id}` et `GET /pots/{id}/settlement-proposals`).
- **Factoriser cette logique** dans une méthode privée unique de `ReadPot` afin d'éliminer tout risque de divergence future entre les routes courantes.
- **Éradiquer la contradiction documentaire** (`FND-t3-contradiction-minversion-503-vs-404`) et **expliciter le contrat de polling client** pour `CE-01`.

### 5.3 Matrice normative exacte `minVersion` (`GET /pots/{id}?minVersion=V` et `GET /pots/{id}/settlement-proposals?minVersion=V`)

| Cas d'appel | État dans `pocoma_read` | Code HTTP | Justification (SRM / SPEC-06) |
| :--- | :--- | :---: | :--- |
| `minVersion` malformé, `< 0`, ou dupliqué | Non consulté | **`400`** | Validation pré-sémaphore (`ReadController.number`, `ReadPot.current`). |
| JWT invalide / expiré / manquant | Non consulté | **`401`** | Validation pré-sémaphore (`HttpSecurityConfiguration`). |
| `Binding` absent, inactif ou `X-Pocoma-Binding-Token` erroné | `read_current_binding` | **`404`** | Opacité `SEC-01` (`CNV-opaque-404-and-pre-semaphore-validation`). |
| **Nouveau Pot (`CreatePot`, `V=1`)** pas encore projeté | `read_current_pot` absent | **`404`** | Aucune preuve READ d'autorisation (`SPEC-06` §81, `CE-01`). **Transitoire : le client doit continuer le polling.** |
| **Nouveau participant rattaché à `V`** (`AttachShareholderViaInvitation` / `AddShareholders`) alors que READ est à `W < V` | `read_current_pot = W`, appelant absent de `authorizedUserIds(W)` | **`404`** | Indistinguable d'un non-membre tant que `V` n'est pas projeté (`SEC-01`, `CE-01`). **Transitoire : le client doit continuer le polling.** |
| Appelant non autorisé (même avec `minVersion = Long.MAX_VALUE`) | `read_current_pot = W`, appelant absent de `authorizedUserIds(W)` | **`404`** | Anti-oracle `SEC-01` (`GRT-opaque-404-non-disclosure-and-secret-confidentiality`). |
| Pot supprimé (`DeletePot`, version terminale `D`) | `PotVersion(D).deleted() == true` | **`404`** | État courant masqué même avec `minVersion` (`ReadHttpContractTest#historicalAccessAndDeletion`). |
| **Participant déjà autorisé à `W`**, mais `W < minVersion` | `read_current_pot = W < V`, appelant dans `authorizedUserIds(W)` | **`503`** | Retard de projection autorisée (`ReadPot.NotReady`, `SPEC-04` §107, `SPEC-06` §79). **Transitoire : retry avec backoff.** |
| Participant autorisé à `W >= minVersion`, mais `PotBalance(W)` ou `SubobjectVersion` manquant | Dépendance incomplète à `W` | **`503`** | Cohérence mono-version stricte (`GRT-single-version-read-completeness-no-mixing`). |
| Participant autorisé à `W >= minVersion`, toutes dépendances présentes et dans `ReadLimits.responseBudget()` | Complet à `W` | **`200`** | Retourne la version `W >= minVersion` (jamais de mélange inter-versions). |
| Saturation `Q_http`/`Q_sql`, maintenance READ, dépassement deadline 5 s ou dépassement `responseBudget` / `OUTPUT_BYTES` | Transversal | **`503`** | Protection de charge (`ReadTransport`, `ReadExecution`, `ReadPot.fits`). |

### 5.4 Alignements documentaires exacts à réaliser

1. **`docs/guides/queries.md`** :
   - Remplacer la ligne 20 (*"Until the projection reaches `minVersion=V`, or if the user is not authorized, the API returns `404 Not Found`."*) par la distinction exacte :
     - **`503 Service Unavailable`** si vous êtes déjà autorisé sur la version courante matérialisée `W < V` (ou si une dépendance de la version `W` est encore en cours de matérialisation) ;
     - **`404 Not Found`** si le Pot n'est pas encore matérialisé du tout (ex. juste après `CreatePot`), si votre rattachement au Pot à la version `V` n'est pas encore matérialisé (ex. juste après `AttachShareholderViaInvitation`), si le Pot a été supprimé, ou si vous n'êtes pas autorisé.
   - Ajouter une note explicite sur le **contrat de polling client** : après `CommandResult(COMPLETED, resultingPotVersion=V)`, le client doit réessayer avec backoff borné sur **`404` ET `503`** jusqu'à obtenir `200` (version `W >= V`).
   - Ajouter une section dédiée aux propositions de remboursement (`GET /pots/{id}/settlement-proposals?minVersion=V` et `GET /pots/{id}/versions/{V}/settlement-proposals`) précisant le format rationnel exact `{"n","d"}`, le déterminisme et l'absence d'arrondi monétaire.
2. **`docs/reference/api.md`** :
   - Mettre à jour la ligne `GET /pots/{id}?minVersion=V` (`200`, `404`, ou `503` si autorisé mais `W < V` ou dépendance incomplète).
   - Ajouter les deux routes `settlement-proposals` au catalogue READ (§2).
   - Mettre à jour la ligne `503` du tableau §4 pour inclure explicitement le retard de projection autorisée (`minVersion` non encore atteinte ou dépendance de version manquante).
3. **`docs/v3/L7_Local_Playground_Public_API.md`** :
   - Ajouter les deux routes `settlement-proposals` et rappeler explicitement le comportement `404`/`503` lors du polling post-`CreatePot` / post-adhésion.

---

## 6. Risques, cas limites et compromis anticipés (ancrés SRM)

| Risque / Cas limite | Élément SRM associé | Mitigation concrète dans ce plan |
| :--- | :--- | :--- |
| **Oracle d'existence via `minVersion` ou `settlement-proposals`** | `GRT-opaque-404-non-disclosure-and-secret-confidentiality`, `CNV-opaque-404-and-pre-semaphore-validation` | Ordre strict `Binding -> PotVersion -> authorizedUserIds -> minVersion -> PotBalance`. Corps `404` uniforme `<= 1024` octets, `Cache-Control: no-store`. Testé explicitement sur `settlement-proposals` avec `minVersion = Long.MAX_VALUE`. |
| **Faux négatif client après `CreatePot` ou `AttachShareholderViaInvitation`** | `FND-cross-projection-404-on-new-pot-or-newly-joined-member`, `SCN-cross-projection-404-race`, *defeater* `CE-01` | Documenté normativement dans `queries.md` / `api.md` (polling sur `404` et `503`) et couvert par des tests contractuels dédiés dans `ReadHttpContractTest`. |
| **Explosion des dénominateurs `BigInteger` et pression mémoire sous `Q=8` / `-Xmx512m`** | `GRT-exact-rational-zero-sum-balance`, *defeater* `CE-04`, `THR-bigint-rational-growth-and-quarantine-stall`, `FND-tautological-wakeup-test-and-q8-memory-proof-gap` (`BLIND-02`), `CNV-bounded-read-response-budget-and-memory` | Algorithme $O(N \log N)$ produisant au plus $N - 1$ transferts (jamais quadratique), facturé par `ReadPot.fits()` sur `ReadLimits.responseBudget()` (16 Mo) avant sérialisation + plafond `OUTPUT_BYTES = 4 MiB` dans `ReadTransport`. Les endpoints `settlement-proposals` sont séparés de `GET /pots/{id}` pour ne pas alourdir les lectures nominales. |
| **Non-déterminisme des propositions de remboursement** | `CNV-deterministic-canonical-ordering` | Comparateur total `(amount DESC, ShareholderId.value().toString() ASC)` sur les deux tas + tri final par `(payerId, payeeId)`. Test unitaire de permutation aléatoire des entrées vérifiant l'égalité stricte des sorties. |
| **Incohérence mono-version ou corruption silencieuse de `PotBalance`** | `GRT-single-version-read-completeness-no-mixing`, `CNV-two-tier-sql-fencing-and-no-silent-fallback`, `CNV-pure-jdbc-explicit-transactions-no-jpa` | Lecture de `PotVersion` et `PotBalance` dans le même snapshot `REPEATABLE_READ` (`ReadExecution`), vérification `balance.potId() == pot && balance.version() == version` et `verifyBalanceKeys(...)` ; toute corruption lève `IllegalStateException` (jamais de recalcul silencieux). |
| **Pot sans dépense / soldes tous nuls / 1 seul participant / `Shareholder` supprimé** | `GRT-exact-rational-zero-sum-balance`, `GRT-reimbursement-proposal-conformance` | Retourne `200` avec `transfers: []`. Les `Shareholder` supprimés portent un solde `0/1` et sont exclus des transferts. |
| **Pot supprimé (`DeletePot` à `D`)** | `GRT-opaque-404-non-disclosure-and-secret-confidentiality` | `GET /pots/{id}/settlement-proposals` et `GET /pots/{id}/versions/{D}/settlement-proposals` renvoient `404` ; `GET /pots/{id}/versions/{V}/settlement-proposals` pour `V < D` reste accessible aux membres autorisés à `V`. |
| **Absence de devise / arrondi monétaire** | `ADR-positions-only-no-settlement-engine`, `FND-knowledge-gaps-retention-revocation-and-quarantine-ops` | Compromis assumé : montants exacts en rationnels `{"n","d"}` ; toute règle d'arrondi monétaire ultérieure devra faire l'objet d'un ADR dédié sans altérer la position rationnelle canonique (`CNV-exact-rational-no-floats`). |
| **Tests tautologiques** | `CNV-slice-verification-policy-and-non-tautological-tests`, `FND-tautological-wakeup-test-and-q8-memory-proof-gap` (`BLIND-01`) | Tous les tests invoquent directement `SettlementProposalCalculator`, `ReadPot`, `ReadExecution`, `ReadTransport` et `PocomaWebReadApplication` (Testcontainers PostgreSQL), jamais de logique recopiée en test. |

---

## 7. Plan de tests et stratégie de vérification Maven

### 7.1 Tests unitaires et contractuels à ajouter / enrichir

1. **`app/domain-pot` — `SettlementProposalCalculatorTest` (nouveau)** :
   - Cas nominaux : 2 participants, 3 participants avec fractions irréductibles (`100/3`, `-50/3`, `-50/3`), multi-débiteurs / multi-créanciers, Pot équilibré (`transfers` vide), `Shareholder` supprimé à `0/1`.
   - **Preuve de conformité algébrique (`GRT-reimbursement-proposal-conformance`)** : sur des vecteurs générés (y compris 100 participants et grands `BigInteger` > 64 bits), vérifier pour chaque `ShareholderId` que `(reçus - payés) == balance(s)` en `Fraction`, que `amount > 0`, `payerId != payeeId`, et `transfers.size() <= nonZeroCount - 1`.
   - **Preuve de déterminisme (`CNV-deterministic-canonical-ordering`)** : permuter l'ordre d'insertion d'une `LinkedHashMap` d'entrée (notamment avec montants égaux / égalités de dettes et créances) et vérifier l'identité exacte de la liste retournée.
   - Cas invalides : vecteur non équilibré (`sum != 0/1`) → `IllegalArgumentException`, `null` → `NullPointerException`.

2. **`app/engine-read-pot` — `ReadPotSettlementAndMinVersionTest` (nouveau)** :
   - Exerce directement `ReadPot` avec des doubles de `PotVersionStore`, `PotBalanceStore`, `BindingReader` :
     - `currentSettlementProposals` et `settlementProposalsAt` : nominal, `PotBalance` absent → `NotReady`, `PotBalance` corrompu (`foreign Balance` ou clés manquantes) → `IllegalStateException` (non avalée), dépassement `ReadLimits.responseBudget()` → `Unavailable`.
     - Matrice complète `minVersion` sur `current` et `currentSettlementProposals` : `V=1` absent → `NotFound`, nouveau participant à `V` absent de `W < V` → `NotFound`, participant déjà membre à `W < V` → `NotReady`, Pot supprimé → `NotFound`, non-membre avec `minVersion = Long.MAX_VALUE` → `NotFound`.

3. **`app/engine-read-execution` — enrichir `ReadExecutionTest`** :
   - Vérifier validation pré-sémaphore (`minVersion < 0`, `version < 1`, token vide → `InvalidInput` sans acquérir `quota`), saturation de `quota` → `Unavailable`, et enregistrement des métriques `ReadObservation`.

4. **`app/supra-web-read` — enrichir `ReadTransportUnitTest`** :
   - Vérifier `ReadTransport.classify(...)` pour `/api/v3/pots/{id}/settlement-proposals` (`"settlement_proposals_current"`) et `/api/v3/pots/{id}/versions/3/settlement-proposals` (`"settlement_proposals_version"`).

5. **`app/runtime-web-read` — enrichir `ReadHttpContractTest`** (PostgreSQL Testcontainers réel) :
   - Ajouter `/pots/{POT}/settlement-proposals` et `/pots/{POT}/versions/1/settlement-proposals` dans `missingBearer()` (`401` avec zéro SQL).
   - **Nouveau test `settlementProposalsCurrentAndHistorical()`** :
     - Vérifier `200`, structure JSON exacte `{potId, potVersion, transfers:[{payerId, payeeId, amount:{n,d}}]}`, somme nette par participant égale à `GET .../balance`, `Cache-Control: no-store`, zéro `PocomaUserId`.
     - Vérifier historique exact `V=1` même après révocation en `V=2` et suppression `DeletePot` en `V=3` (`404` sur courant et `V=3`, `200` sur `V=1`).
     - Vérifier `404` opaque pour non-membre (y compris avec `minVersion=Long.MAX_VALUE`), `503` pour membre autorisé quand `minVersion > W` ou `PotBalance` absent, `400` sur query inconnue ou `minVersion` invalide.
   - **Nouveau test `minVersionCrossProjectionSemanticsCe01()`** :
     - **Scénario `CreatePot` (`V=1`)** : Pot absent de `read_current_pot` → `GET /pots/{id}?minVersion=1` et `GET /pots/{id}/settlement-proposals?minVersion=1` renvoient `404` (corps opaque uniforme) ; après matérialisation de `V=1` → `200`.
     - **Scénario nouveau membre à `V=2`** : `W=1` matérialisé avec `{OWNER}`, `OTHER` (futur membre à `V=2`) appelle `GET /pots/{id}?minVersion=2` → `404` (pas `503`, anti-oracle `SEC-01`), tandis que `OWNER` appelle `GET /pots/{id}?minVersion=2` → `503` ; après matérialisation de `V=2` avec `{OWNER, OTHER}`, les deux obtiennent `200` (`potVersion: 2`).

### 7.2 Séquence exacte d'exécution Maven (conforme à `Reactor_Verification_Policy.md`)

Depuis `/Users/julien.guezennec/Dev/projects/pocoma/app` :

1. **Boucle rapide unitaire (sans Docker)** :
   ```bash
   ./mvnw -pl domain-pot,contract-read-query,engine-read-pot,engine-read-execution,supra-web-read test
   ```
2. **Preuve canonique de la tranche `WEB` (avec PostgreSQL Testcontainers)** :
   ```bash
   ./mvnw -pl runtime-web-write,runtime-web-read -am test
   ```
3. **Ce qui n'est PAS exécuté par défaut** :
   - `./mvnw -pl architecture-tests -am test` : **non requis** tant qu'aucun `pom.xml` ni aucune frontière de module ne change (à déclencher uniquement sur condition d'escalade §17.2).
   - `./mvnw test` (réacteur complet) : **proscrit** par défaut (§18, §32) ; réservé à une porte Wave / intégration `main`.

### 7.3 Rapport post-implémentation obligatoire (`AGENTS.md` & `Reactor_Verification_Policy.md` §30)

À l'issue de l'implémentation, l'exécutant devra rapporter explicitement :
- la tranche déclarée (`WEB`) et les modules réellement modifiés ;
- les commandes Maven effectivement exécutées et leur résultat ;
- tout franchissement de tranche inattendu (`NONE` attendu) ;
- le statut des portes globales (`architecture-tests: NOT REQUIRED`, `Full reactor: NOT REQUIRED`, `Database verification: NONE`).
