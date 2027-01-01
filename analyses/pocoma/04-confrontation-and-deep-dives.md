# Phase 3 — Dossier de Confrontation Scientifique sur POCOMA

Modèle structuré validé : [pocoma-solution-model.json](model/pocoma-solution-model.json) (`SRM v1.1`, `252` nœuds, `535` relations, `0` erreur)
Artefacts d'extraction à triple aveugle :
- Inventaire & Pare-feux : [00-source-inventory.json](00-source-inventory.json)
- Analyse Descendante (`T0 + T3`, 80 nœuds) : [01-top-down-analysis.json](01-top-down-analysis.json)
- Analyse Ascendante (`T1` pur, 148 nœuds) : [02-bottom-up-analysis.json](02-bottom-up-analysis.json)
- Audit Falsificationniste des Preuves (`T2 + T4`, 43 nœuds) : [03-evidence-assessment.json](03-evidence-assessment.json)
- Épreuve par Contre-exemples (`Agent 05`) : [05-counter-examples-audit.json](05-counter-examples-audit.json)

---

## 1. Référentiel d'étude et hygiène méthodologique

1. **Révision Git et état physique étudiés** :
   - Dépôt : `/Users/julien.guezennec/Dev/projects/pocoma`, branche `main`, `HEAD = f52ac322e1cb28ccb6eadf6d0340508d9a597c4e`.
   - **Overlay local préexistant détecté dès l'Étape 0** : 22 fichiers modifiés non commis + 1 rapport non suivi (`docs/v3/S1-00_Global_Intent_Uniqueness_Report.md`, datés du `2026-12-01`) portant sur l'unicité globale des clés d'idempotence d'admission (`S1-00`).
   - **Preuve de non-altération** : l'empreinte SHA-256 conjointe `(HEAD + git status --porcelain + git diff HEAD)` est demeurée strictement constante à `d207d92edf51f6ad0c33285b42727830b410693207d012d5007f8b91274970f9` avant, pendant et après l'étude.
2. **Découverte d'hygiène dès la cartographie (`Agent 00`)** :
   - Les répertoires compilés `app/**/target/test-classes/db/migration/` contenaient encore sur disque **31 migrations SQL historiques de l'ancienne architecture V2 (`V1` à `V31`)** supprimées des sources actives V3 (`src/main/resources/`). Leur exclusion formelle dès `00-source-inventory.json` a évité une contamination massive de l'analyse ascendante.
3. **Distribution du modèle consolidé (`252` nœuds, `535` relations)** :
   - `L0_WORLD` : 12 | `L1_PURPOSE` : 3 | `L2_RESPONSIBILITY` : 22 (7 `Responsibility` + 15 `InformationRepresentation`) | `L3_GUARANTEE` : 20 | `L4_CAPABILITY` : 15 | `L5_DESIGN` : 16 (11 `DesignConstruct` + 5 `DesignDecision`) | `L6_IMPLEMENTATION` : 91 (couvrant 100 % des 43 modules Maven, des 10 conteneurs T1A, des schémas SQL actifs et des classes critiques) | `TRANSVERSE` : 73 (24 `Evidence`, 18 `Assumption`, 19 `ThreatOrFailureMode`, 12 `EpistemicFinding`).

---

## 2. Confrontation globale sur les 9 questions du cas d'étude

| Question de cadrage (`pocoma-case-study.md`) | Intention déclarée (`T0` / `T3`) | Réalité exécutable (`T1`) et Preuves (`T2` / `T4`) | Verdict épistémique |
| :--- | :--- | :--- | :--- |
| **1. Quelles données font autorité ?** | `SPEC-03/04` et `overview.md` désignent PostgreSQL WRITE (`pocoma_write.v3_write`) comme seule autorité transactionnelle sur les admissions, événements, liaisons d'identité, baux et séquences ; Core NATS et `pocoma_read` sont non autoritaires. | Confirmé physiquement : ségrégation SQL stricte des rôles (`grant-l5-admission.sql`, `grant-l7-http-read.sql`), `http-read` n'a aucune connexion vers `pocoma_write`, et toute projection READ est reconstructible depuis `pocoma_write`. **Mais** vis-à-vis du monde réel, ce sont les *déclarations mutables des membres actifs* qui font autorité, sans preuve externe de paiement. | `VERIFIED_IN_SCOPE` (autorité interne) / `CONDITIONAL` (autorité sociale) |
| **2. Distinction déclarations utilisateurs vs événements financiers réels ?** | `T0` distingue l'avance financière réelle et la dépense déclarée. `T3` (`SPEC-01`) ne modélise que des commandes déclaratives sur `Expense` sans pièce justificative, flux bancaire ni validation du payeur. | Aucune distinction dans le code ni le SQL : un `Expense` est une structure déclarative pure (`label`, `LocalDate`, `Amount`, `payerId`, `participants`). Tout utilisateur lié à un `Shareholder` actif du Pot peut modifier ou supprimer la dépense payée par un autre participant (`PotTransitions`). | `IMPLICIT_ASSUMPTION_EXPOSED` (délégation totale à la confiance sociale) |
| **3. Quelles propriétés comptables doivent être préservées ?** | Montants $\ge 0$, poids $> 0$, exactitude rationnelle sans arrondi flottant, somme algébrique des soldes nulle $\sum b_i = 0$, intégrité référentielle des participants/payeurs et immuabilité des versions passées `Pot@V`. | `Fraction(BigInteger, BigInteger)` réduite par PGCD, zéro `float`/`double` dans tout le domaine, garde $\sum b_i = 0/1$ dans `PotBalance`, `PotBalanceBinaryCodec` et `PotBalanceAggregate`. **Nuance majeure** : modifier `defaultWeight` à $V+1$ recalcule *rétroactivement* à $V+1$ toutes les dépenses actives sans poids spécifique, et aucune devise monétaire n'existe. | `VERIFIED_IN_SCOPE` (algèbre exacte) + résidus explicites |
| **4. Quelles garanties sont absolues vs conditionnelles ?** | *Absolues (dans leur périmètre)* : somme nulle rationnelle, non-mélange de versions $V / V+1$ dans une réponse READ, opacité `404` hors collision de clé, fencing mono-gagnant SQL. *Conditionnelles* : fidélité au monde réel, fraîcheur temporelle READ, SLO de latence/débit, fenêtre post-`Unlink`. | Confirmé, mais avec deux restrictions découvertes en code : (1) l'opacité inter-utilisateurs est affaiblie par l'oracle `409` global de `S1-00` sur `Idempotency-Key` prédictible ; (2) la précision `BigInteger` non bornée peut entrer en conflit avec le budget fixe `ReadPot.fits()` (`503 Unavailable`). | Arbitré garantie par garantie dans le modèle |
| **5. Quelle fraîcheur des projections est effectivement garantie ?** | Convergence éventuelle garantie sans perte même si NATS est coupé ; SLO `SPEC-09` (`p95 <= 500 ms` à `3 s`, rattrapage `10k <= 5 min` sur Config A). | La **convergence éventuelle** est garantie par le polling SQL permanent (`reconcile-poll=2000ms` en `CONNECTED`, `20ms` en `DEGRADED`/`NOOP`), **sous réserve** qu'un slot n'échoue pas 3 fois (`QUARANTINED`) et hors gel de reprise de bail (`~238,5 s`, `L74-MET-01`). En revanche, les **SLO quantitatifs `SPEC-09` (50 cmd/s, Config A)** ne sont **pas** qualifiés (plafond local `36,83 cmd/s`, reporté à L8). | `PARTIALLY_SUPPORTED` |
| **6. Comment les traitements asynchrones affectent-ils les garanties ?** | Absence de *Read-Your-Own-Writes* immédiat après `202` ; fenêtre consultative post-`Unlink` en READ (`SEC-02`) ; séparation `critical-read-worker` / `pot-read-worker` en topologie T1A. | L'isolation en deux workers READ indépendants crée une **anomalie causale inter-projections (`CE-01`)** : après lecture de `CommandResult(CHANGED, V)`, `GET /pots/{id}?minVersion=V` renvoie **`404`** (et non `503`) sur un Pot nouvellement créé ou pour un actionnaire nouvellement rattaché tant que `pot-read-worker` est en retard. | `SCOPE_MISMATCH` & `ACTIVE_CONTRADICTION` doc |
| **7. Quels mécanismes assurent la cohérence des versions ?** | Concurrence optimiste par sous-composante en WRITE (`observedVersion` + CAS), matérialisation idempotente monotone hors ordre (`PRJ-01..03`) et lecture complète d'une version unique en READ (`READ-01`). | En WRITE : tables bitemporelles `[active_from, active_to)` + verrous/CAS dans `ExecutePotCommand`. En READ : transaction `REPEATABLE_READ` dans `ReadPot` vérifiant la présence conjointe de `PotVersion(V)`, de ses feuilles Radix-16 et de `PotBalance(V)` (`503 NotReady` si partiel), avec somme SHA-256. | `VERIFIED_IN_SCOPE` (intra-projection Pot) |
| **8. Quelles propriétés sont réellement couvertes par les tests ?** | `README.md` affiche `1 222/1 222` tests Maven, `52/52` `architecture-tests`, `143/143` CLI Python et `118/118` Bruno E2E `PASS`. | Excellente couverture des invariants rationnels, de l'incrémentalité `N-M` (oracle aléatoire + permutations), des courses SQL à 2 PID et d'ArchUnit. **Mais** l'audit falsificationniste révèle 7 angles morts (`BLIND-01..07`), dont un **test unitaire tautologique** (`AdmissionWakeupIsolationTest`) et l'absence totale de test mémoire PostgreSQL au quota réellement déployé **`Q=8`** (testé uniquement à `Q=2`). | Écart net entre « 100 % des tests verts » et preuve effective |
| **9. Quelles responsabilités ne sont pas explicitement traitées ?** | `T0` attendait des propositions de remboursement ; `T3` reste silencieux sur plusieurs opérations de cycle de vie. | **1)** Zéro calcul de proposition de remboursement ni commande de règlement dans les 43 modules (`REFUTED`). **2)** Retrait de `Link` rendant `Unlink` destructeur et irréversible pour le `PocomaUserId`. **3)** Aucune devise monétaire. **4)** Aucune révocation anticipée d'invitation avant `expiresAt`. **5)** Aucune politique de purge des clés `S-03` ni CLI publique de sortie de `QUARANTINED`. | `GUARANTEE_WITHOUT_MECHANISM` & `UNKNOWN` |

---

## 3. Approfondissement 1 — Responsabilité de fidélité des positions comptables

L'application des opérateurs de conjonction de **SRM v1.1** (`InformationRepresentation` à 3 stades, `uncoveredResidual` sur `Responsibility` et `violationCondition` sur `Guarantee`) permet de décomposer avec une netteté chirurgicale ce que POCOMA garantit et ce qu'il ne peut pas garantir.

```mermaid
flowchart LR
    W["Monde L0\nAvance réelle & Accord social\n(Devise réelle, Paiement effectif)"]
    A["ACQUISITION_ACT\nCommande HTTP Expense\n(<= 1024 chiffres décimaux)"]
    S["AUTHORITATIVE_STATE\npocoma_write.v3_write\nTables bitemporelles [active_from, active_to)"]
    P["DERIVED_PROJECTION\npocoma_read.v3_read\nPotBalance binaire adressé par SHA-256"]
    R["Règlement / Remboursement\n(Virements en centimes)"]

    W -. "Frontière non gardée\n(Bonne foi, 1 devise implicite,\nédition unilatérale par tout membre)" .-> A
    A -- "HMAC S1-00 + CAS par sous-objet\nFraction(BigInteger) exacte" --> S
    S -- "Matérialisation incrémentale N-M <= 64\nPotBalanceAggregate + fallback complet" --> P
    P -. "RUPTURE (REFUTED vs T0)\nAucun moteur de proposition\nni d'arrondi monétaire" .-> R
```

### 3.1 Ce qui est mathématiquement et transactionnellement verrouillé (`VERIFIED_IN_SCOPE`)

1. **Élimination totale de l'erreur en virgule flottante** :
   - `Fraction` (`app/domain-pot/src/main/java/com/kartaguez/pocoma/domain/pot/value/Fraction.java:8-58`) encode tout nombre sous forme canonique irréductible $(\text{numerator}, \text{denominator}) \in \mathbb{Z} \times \mathbb{N}^*$ réduite par `BigInteger.gcd`, avec représentation unique de zéro (`0/1`). `BigDecimal` n'intervient qu'à la conversion lexicale `Fraction.decimal`, jamais dans les opérations `+`, `-`, `*`, `/`.
2. **Triple défense en profondeur (`DEFENSIVE_REDUNDANT`) sur l'invariant de somme nulle** :
   - **Domaine** : pour chaque dépense active de montant $A$ payée par $p_{\text{pay}}$, le crédit $+A$ et la somme des débits $-\sum_i A \cdot \frac{w_{\text{eff}}(i)}{W_{\text{total}}}$ se compensent exactement dans $\mathbb{Q}$, et le constructeur de `PotBalance` (`PotBalance.java:9`) rejette tout vecteur dont la somme diffère de `0/1`.
   - **Moteur incrémental (`N-M`)** : `PotBalanceAggregate` (`PotBalanceAggregate.java:137-186`) maintient séparément les flux nets à poids explicites (`fixedNet`) et les paniers indexés par sous-ensemble de participants à poids par défaut (`defaultBuckets`), en vérifiant ses deux lois internes de conservation à chaque delta, puis bascule déterministement sur un recalcul complet depuis `pocoma_write` si la distance excède `64` versions/dépenses ou si un `Shareholder` est supprimé (`MaterializePotBalance.java:107-121`).
   - **Stockage READ** : `PotBalanceBinaryCodec.encode` (`PotBalanceBinaryCodec.java:63-69`) revérifie la somme nulle à la sérialisation binaire et déduplique le blob par empreinte `SHA-256` avec vérification d'égalité octet-à-octet anti-collision.

### 3.2 Les cinq failles et résidus non couverts révélés par la confrontation

1. **Absence totale de moteur de propositions de remboursement (`FND-missing-reimbursement-proposals-and-settlements`)** :
   - Contrairement à la responsabilité initiale formulée dans `context/pocoma-case-study.md:24`, l'exploration exhaustive des 43 modules prouve qu'il n'existe **aucune** capacité de calcul de virements de remboursement, **aucune** politique de répartition des centimes indivisibles (les soldes exposés par `GET .../balance` restent des fractions exactes telles que `100/3`), ni **aucune** commande métier distinguant un remboursement d'une dépense ordinaire.
2. **Rétroactivité implicite du `defaultWeight` sur le passé actif** :
   - Lorsqu'une dépense est créée sans poids spécifique pour ses participants, elle ne fige pas le `defaultWeight` en vigueur à la date de la dépense : elle référence dynamiquement le `defaultWeight` courant de chaque `Shareholder`. Ainsi, modifier le `defaultWeight` d'un participant à la version $V+1$ **modifie rétroactivement la répartition de toutes les dépenses antérieures non pondérées explicitement** dans `Pot@(V+1)` (seule la consultation archéologique de `Pot@V` conserve l'ancienne position).
3. **Pouvoir de modification unilatérale sans contrôle du payeur** :
   - Tout utilisateur rattaché à n'importe quel `Shareholder` actif du Pot possède les mêmes droits d'écriture sur **toutes** les dépenses du Pot : Bob peut réduire, réaffecter ou supprimer la dépense payée par Alice sans son consentement.
4. **Absence de devise monétaire et de consolidation par utilisateur** :
   - `Amount` est un scalaire rationnel sans unité (`EUR`, `USD`, `CHF` inconnus du modèle) ; en outre, un même `PocomaUser` autorisé à occuper plusieurs `Shareholder` dans un même Pot reçoit des soldes séparés par place comptable, jamais consolidés par personne.
5. **Conflit asymptotique entre rationnels non bornés et budget HTTP borné (`CE-04`) & lacune bitemporelle SQL** :
   - Bien que l'admission HTTP borne la saisie unitaire à `1024` chiffres (`AdmissionHttpConfiguration.java:161`), une suite de dépenses sous poids totaux premiers entre eux fait croître exponentiellement la représentation décimale irréductible des soldes jusqu'à franchir `ReadPot.fits()` (`ReadPot.java:286-352`), bloquant alors la lecture en `503 Unavailable`. Côté SQL WRITE, `L1_F2_Invariant_Matrix.md:14` confirme l'absence de contrainte PostgreSQL `EXCLUDE USING gist` sur les intervalles bitemporels historiques déjà clos `[active_from, active_to)`.

---

## 4. Approfondissement 2 — Garanties associées aux traitements asynchrones

L'opérateur `causalRole` de **SRM v1.1** (`CONSTITUTIVE_NECESSARY` vs `ACCELERATING_OPTIMIZATION` vs `DEFENSIVE_REDUNDANT`) dissipe ici une confusion classique des architectures hybrides SGBD + broker de messages.

### 4.1 Décomposition causale exacte : Sûreté vs Complétude vs Latence

```mermaid
flowchart TB
    subgraph ADM["1. Admission HTTP (http-write)"]
        H1["Transaction SQL pocoma_write\nHMAC S1-00 + Insertion intention\n[CONSTITUTIVE_NECESSARY]"]
        N1["Publication post-COMMIT Core NATS\n0 octet (masque coalescent 28 bits)\n[ACCELERATING_OPTIMIZATION]"]
        H1 --> N1
    end

    subgraph EXEC["2. Exécution Métier (command-worker — 8 partitions)"]
        L1["Bail découverte 30s (partition_ownership)\n+ CAS discovery_checkpoint\n[CONSTITUTIVE_NECESSARY]"]
        F1["Claim slot 60s (consumption_slot)\nprotectFinal FOR UPDATE + clock_timestamp()\n[CONSTITUTIVE_NECESSARY]"]
        P1["Polling permanent (2000ms / 20ms DEGRADED)\n[CONSTITUTIVE_NECESSARY]"]
        L1 --> F1
        P1 --> L1
    end

    subgraph MAT["3. Matérialisation T1A Isolée (pocoma_read)"]
        CW["critical-read-worker (12 parts)\nCommandResult, IdentityResult, CurrentBinding"]
        PW["pot-read-worker (16 parts)\nPotVersion (Radix-16), PotBalance, PotVisibility"]
    end

    subgraph RD["4. Lecture HTTP (http-read — Q=8)"]
        RP["Snapshot REPEATABLE_READ intra-Pot\nSANS barrière avec CommandResult\n-> 404 possible après CHANGED (CE-01)"]
    end

    H1 ==> L1
    N1 -. "Indice volatil\nperte 100% tolérée" .-> EXEC
    F1 ==> CW & PW
    CW & PW ==> RP
```

1. **Pourquoi le fencing SQL résiste même à une pause GC après vérification du bail (`CE-02` éliminé)** :
   - La documentation générale résume le mécanisme par « baux de 30 s + `renewBatch` + fencing strict ». L'analyse ascendante du code (`JdbcConsumptionSlotStore.java:293-336`) révèle une architecture à **deux étages** bien plus subtile :
     - Le bail de **30 s** (`partition_ownership`) ne protège que la **découverte** et l'insertion de slots (`DiscoveryEngine`).
     - L'écriture finale des effets est protégée par un **claim de slot de 60 s** (`consumption_slot`) via `protectFinal` : la transaction finale exécute d'abord `SELECT ... FROM consumption_slot ... FOR UPDATE`, **puis** interroge `SELECT clock_timestamp()` dans un second énoncé SQL après l'attente éventuelle du verrou, écrit ses effets dans la même base PostgreSQL (`pocoma_write` pour `command-worker`, `pocoma_read` pour `*-read-worker`) et supprime le slot (`deleteProtected`).
     - **Conséquence mathématique** : si un worker subit une pause GC de 20 secondes *après* `protectFinal` et *avant* `COMMIT`, il détient le verrou ligne exclusif PostgreSQL sur `consumption_slot` ; tout worker concurrent utilisant `FOR UPDATE SKIP LOCKED` (`lockKeys`, ligne 61) est physiquement empêché de reprendre le slot jusqu'au `COMMIT` ou `ROLLBACK`. Le split-brain intra-base est éliminé.

2. **Le rôle strictement non constitutif de Core NATS (`ACCELERATING_OPTIMIZATION`) — et sa limite** :
   - Core NATS transporte uniquement des notifications de 0 octet (`pocoma.v3.wakeup.<family>.<partition>`), sans JetStream, émises après `COMMIT` SQL. `NatsWakeupTransport` exige un `flush(2s)` réussi avant de passer à l'état `CONNECTED` (`reconcile-poll=2000ms`), et bascule immédiatement en `DEGRADED` (`fallback-max-poll=20ms`) en cas de perte du broker.
   - **Limite empirique (`RES-T1A-BACKLOG-01`)** : si Core NATS abaisse la latence unitaire au repos, le dossier L7.5 établit qu'il n'apporte **aucun gain significatif** lors du drainage d'un backlog massif de 10 000 événements, où le débit reste gouverné par les transactions PostgreSQL.

### 4.2 Les quatre vulnérabilités et anomalies asynchrones mises au jour

1. **Incohérence causale inter-projections et paradoxe du `404` post-`CHANGED` (`CE-01`)** :
   - En topologie T1A, `CommandResult` est projeté par `critical-read-worker` tandis que `PotVersion`, `PotBalance` et `PotVisibility` sont projetés par `pot-read-worker` (partitionné de surcroît par `event_id` aléatoire et non par `pot_id`, autorisant la matérialisation hors ordre de $V+1$ avant $V$).
   - Bien qu'une migration `V5__projection_availability.sql` maintienne par triggers un journal `read_availability_*` dans `pocoma_read`, **le rôle SQL `pocoma_read_http` n'a aucun privilège `SELECT` sur ces tables** (`grant-l7-http-read.sql`) et `http-read` ne les consulte jamais.
   - Dans `ReadPot.java:48` et `71-74`, le contrôle d'existence de `read_current_pot` et d'appartenance de l'utilisateur à `authorizedUserIds()` à la version courante $W$ s'exécute **avant** `if (version < minimum) return new NotReady<>()` (`503`). Dès lors, lorsqu'un client observe `CommandResult(CHANGED, V)` puis appelle immédiatement `GET /api/v3/pots/{potId}?minVersion=V` :
     - s'il vient de créer le Pot ($V=1$) ou de rejoindre le Pot par invitation à la version $V > W$, il reçoit **`HTTP 404 Not Found`** au lieu de `503 Service Unavailable` !
     - à l'inverse, s'il était déjà membre à $W < V$, il reçoit **`HTTP 503`**, ce qui **contredit frontalement** `docs/guides/queries.md:19` et `docs/reference/api.md:37` qui promettent `404` tant que `minVersion` n'est pas atteinte !

2. **Auto-asphyxie silencieuse de `http-write` sur commits SQL `UNKNOWN` (`CE-06`)** :
   - `AdmissionTransport` dispose d'une capacité totale de **4 permis** en topologie T1A. Si un timeout survient pendant le `COMMIT` SQL d'admission et que l'inspection `pg_stat_activity` ne confirme pas la terminaison de la session sous `4 s`, le permis est marqué `UNRESOLVED` et **définitivement brûlé** pour prévenir toute exécution hors borne — mais `/actuator/health/readiness` demeure `UP`. Après 4 incidents réseau transitoires de ce type, le conteneur `http-write` rejette 100 % du trafic tout en apparaissant sain à l'orchestrateur.

3. **Fenêtre de reprise de ~240 s (`L74-MET-01`) et impasse opérationnelle de `QUARANTINED`** :
   - En configuration réelle de bail long, la perte brutale d'un worker gèle ses partitions pendant **~238,5 s** (masqué dans `L73TerminationCrashAndCompositePostgresTest` qui écrase les durées à `1,5 s`). Par ailleurs, tout consommable subissant 3 échecs techniques espacés de `30 s` tombe à l'état `QUARANTINED`, bloquant silencieusement la convergence de sa ressource sans qu'aucune commande publique ou CLI de réactivation ne soit spécifiée (`UNKNOWN`).

4. **Asymétries asynchrones de révocation après `Unlink`** :
   - En WRITE, `ExecutePotCommand` verrouille `v3_eui_authority` (`FOR UPDATE`), bloquant immédiatement toute commande en vol d'un utilisateur délié (`INVALID_BINDING`).
   - En READ, non seulement l'ancien `BindingToken` reste valide pendant une fenêtre sans SLO (`SEC-02`), mais `GET /api/v3/invitations/by-creation-request/{requestId}` ne vérifie **que** le JWT `(issuer, subject)` sans `BindingToken` : une identité externe explicitement déliée (`Unlink`) peut encore lire et déchiffrer le secret d'une invitation active qu'elle avait créée !

---

## 5. Registre consolidé des Lacunes, Contradictions, Hypothèses implicites et Défauts de preuve

### 5.1 Contradictions actives (`CONTRADICTED`)
1. **`FND-t3-contradiction-minversion-503-vs-404`** : `SPEC-04 §10` / `SPEC-06 §4` / `ReadPot.java:74` renvoient **`503`** à un membre autorisé quand $W < \text{minVersion}$, alors que `docs/guides/queries.md:19` et `docs/reference/api.md:37` déclarent **`404`**.
2. **`FND-s100-uncommitted-overlay-cross-user-oracle-and-test-drift`** : `SPEC-06 §2 (S-03)` et `HmacAdmissionProtection` imposent une unicité **globale** inter-utilisateurs de `Idempotency-Key` (créant un oracle `409` entre utilisateurs distincts), en contradiction directe avec `docs/guides/commands.md:16` qui affirme l'isolation des clés par identité appelante — et `commands.md:55` exige `observedVersion == currentVersion` en contradiction avec `SPEC-01 §6` et `ExecutePotCommand`.
3. **`FND-doctor-disk-check-debt-register-contradiction`** : la dette `DEBT-L7LB-01` est fermée dans `docs/internal/debts/DOCTOR_DISK_CHECK/Debt.md:3` et vérifiée en test, mais déclarée `OPEN` dans `docs/internal/debts/README.md:15`.

### 5.2 Lacunes fonctionnelles, éléments orphelins et inconnues (`UNKNOWN`)
1. **Responsabilité non implémentée (`REFUTED` vs `T0`)** : absence totale de propositions de remboursement, d'arrondi monétaire et d'enregistrement de règlement.
2. **Vestiges et structures orphelines (`ORPHAN_MECHANISM`)** :
   - Table SQL `v3_write.v3_link_proposal` créée dans `V1__initial_schema.sql` alors que le cas d'usage `Link` est rejeté partout en Java (rendant de surcroît tout `Unlink` irréversible pour le `PocomaUserId`).
   - Catalogue V5 `v3_read.read_availability_*` alimenté par triggers `ENABLE ALWAYS` à chaque matérialisation, mais inaccessible à `pocoma_read_http` et inutilisé pour coordonner les lectures HTTP inter-projections.
   - Fichier statique `docker-compose.v3-five-runtimes.yml` dépourvu des variables `POCOMA_INVITATION_*` et utilisant des secrets HMAC nuls factices (ne fonctionne nominalement que piloté par `./pocoma-local`).
3. **Cinq zones `UNKNOWN`** : devise monétaire des Pots, révocation anticipée d'une invitation active avant `expiresAt`, politique de rétention/purge de la table d'idempotence `S-03`, procédure/outil opérationnel de sortie de `QUARANTINED`, et usage réel d'*entitlements* OIDC au-delà de `openid`.

### 5.3 Hypothèses implicites majeures exposées (`IMPLICIT`)
- **`ASM-honest-and-complete-expense-declarations`** : confiance totale entre co-membres actifs (édition/suppression mutuelle sans approbation du payeur).
- **`ASM-single-commensurable-currency-per-pot`** : commensurabilité monétaire implicite de toutes les dépenses d'un Pot.
- **`ASM-client-globally-unpredictable-idempotency-keys`** : les clients doivent générer des UUID/clés à haute entropie sous peine de collisions `409` inter-utilisateurs (`S1-00`).
- **`ASM-zero-clock-skew-between-keycloak-and-http-runtimes`** : validation JWT configurée avec `0 s` de tolérance d'horloge (`auth_time <= iat < exp`).
- **`ASM-external-supervisor-restarts-drained-or-exhausted-jvms`** : hypothèse d'un opérateur externe détectant via métriques Prometheus l'épuisement des 4 permis `UNRESOLVED` puisque `/actuator/health/readiness` reste vert.

### 5.4 Propriétés insuffisamment vérifiées (Angles morts probatoires `T2` / `T4`)
1. **`BLIND-01` (Critique — Test tautologique)** : `AdmissionWakeupIsolationTest.java:41-52` teste une lambda locale écrite dans le test lui-même et n'invoque jamais `AdmissionHttpConfiguration.commandAdmission` ni `identityAdmission`.
2. **`BLIND-02` (Haute — Écart `Q=2` testé vs `Q=8` déployé)** : `ReadQuotaPostgresTest` certifie l'enveloppe mémoire `-Xmx512m` avec 2 Grands Pots simultanés (`Q=2`), alors que la topologie de référence déploie `http-read` avec **`Q=8`** (`8 × ~4 Mio` concurrents non éprouvés contre PostgreSQL).
3. **`BLIND-04` & `BLIND-05` (Substituts et compression temporelle)** : `RenewalServiceLeaseRetryTest` teste une réimplémentation locale de `ConsumptionSafety` ; `BatchLeaseRenewalPostgresTest` tourne sur PostgreSQL 16 avec un DDL inline hors migrations Flyway PG 17 ; `L73TerminationCrashAndCompositePostgresTest` compresse les baux à `1,5 s` et accepte `CLAIM_LOST || COMMITTED`.
4. **`BLIND-06` (Régression active de la suite méta)** : dans l'état actuel du disque (`S1-00`), `scripts/testing/test_verification.py` échoue (`28` tests attendus dans la recette `foundation` contre `30` présents suite à l'ajout de `SpringAttemptTransactionsAfterCommitTest`).
5. **Réserves L8 non qualifiées** : débit cible `50 cmd/s` (plafonné localement à `36,83 cmd/s`), volumétrie `10k/1M`–`100k/10M`, HA multi-nœuds, cluster NATS, TLS/mTLS et kill Docker externe en plein calcul (`L74-SAFETY-01`).
