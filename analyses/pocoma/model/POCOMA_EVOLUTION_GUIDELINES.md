# Guidelines d'Évolution et Conventions d'Ingénierie — POCOMA (Asynchronous Transactional CQRS Pot & Accounting Platform)

> Généré automatiquement depuis le modèle SRM `pocoma-v3-srm-1-2` (`schemaVersion: 1.2.0`, Git `f52ac322e1`).
> Ce document explicite les choix structurants et les conventions explicites ou implicites (« l'esprit du code ») que toute évolution doit respecter afin d'éviter la dette architecturale et les régressions silencieuses.

## Décisions Structurantes d'Architecture (ADR) à ne pas contredire

- **`ADR-cqrs-five-runtimes-async-split` — Séparation CQRS asynchrone en 5 runtimes JVM spécialisés et 2 bases PostgreSQL sans transaction distribuée** : Décision déduite de docker-compose.v3-five-runtimes.yml et des modules compose-* : découpler totalement l'admission HTTP 202, l'exécution WRITE, la matérialisation critique (résultats + bindings), la matérialisation métier Pot (version, solde, visibilité, invitation) et la lecture HTTP READ.
  - *Compromis assumé* : Élimine tout couplage de disponibilité entre lecture et écriture, mais induit une fraîcheur éventuelle asynchrone et des fenêtres de décalage inter-projections (CommandResult visible avant PotVersion/PotBalance, révocation Unlink différée en lecture).
- **`ADR-event-id-sharding-over-pot-affinity` — Partitionnement des consommations d'événements par SHA-256(family, event_id) plutôt que par pot_id** : Décision déduite de RoutingV1 et consumption_hash_v1 : router tous les consommables (y compris POT_EVENT) par leur identifiant propre event_id aléatoire modulo 4 plutôt que par pot_id.
  - *Compromis assumé* : Répartit uniformément la charge d'un Pot très actif sur les 4 partitions, mais implique que les versions V et V+1 d'un même Pot peuvent être matérialisées concurremment et dans le désordre, imposant des pointeurs monotones (WHERE pot_version < excluded.pot_version) et des lectures tolérantes aux versions intermédiaires manquantes.
- **`ADR-global-idempotency-key-namespace` — Unicité globale inter-utilisateurs et inter-familles de l'empreinte d'Idempotency-Key (S1-00)** : Décision déduite de l'état courant sur disque de v3_admission_association et HmacAdmissionProtection : calculer scope_key_fingerprint uniquement sur clientKey sans inclure l'identité du propriétaire ni la catégorie (COMMAND/IDENTITY).
  - *Compromis assumé* : Garantit qu'une même Idempotency-Key ne peut jamais désigner deux requêtes distinctes dans tout le système, mais provoque des conflits HTTP 409 entre utilisateurs distincts choisissant des clés prévisibles (oracle inter-utilisateurs).
- **`ADR-fail-closed-permit-burn-on-unknown` — Politique fail-closed de non-libération des ressources locales sur issue transactionnelle SQL UNKNOWN** : Décision transversale déduite de AdmissionTransport (UNRESOLVED) et ConsumptionWorker (endOperation -> requestDrain, unresolvedPreparation) : lorsqu'une transaction SQL échoue sans preuve de rollback ni de terminaison du backend PostgreSQL, le permis de capacité est retenu indéfiniment ou le worker passe en DRAINING.
  - *Compromis assumé* : Empêche toute surcharge en cascade de transactions fantômes en vol au-delà du quota borné, mais transforme 4 timeouts SQL non résolus sur http-write en indisponibilité permanente 503 jusqu'au redémarrage du conteneur.
- **`ADR-positions-only-no-settlement-engine` — Périmètre comptable limité aux positions nettes exactes sans moteur de propositions de remboursement** : Décision déduite de l'absence totale de calcul de règlement/remboursement dans domain-pot, domain-projection, engine-* et supra-web-* : le système calcule et expose uniquement le vecteur de soldes nets rationnels par actionnaire.
  - *Compromis assumé* : Évite tout choix arbitraire d'arrondi monétaire ou d'appariement bilatéral des dettes dans le noyau exact, laissant tout calcul éventuel de virements de règlement hors du système backend.

## 1. Frontières d'Architecture et Dépendances Modulaires

### `CNV-acyclic-43-module-boundaries` — Frontières strictes des 43 modules Maven (11 familles acycliques) et pureté de domain-*
- **Statut** : `EXPLICITE — Gardé par test automatisé`
- **Périmètres concernés** : `app/pom.xml`, `domain-*`, `engine-*`, `supra-*`, `compose-*`, `runtime-*`, `architecture-tests`
- **Règle impérative** : Respecter strictement la taxonomie Domain -> Contract -> Port -> Engine -> Orchestrator/Supra -> Infra -> Compose -> Runtime. Les modules domain-* sont 100 % Java pur (aucune dépendance Spring, Jackson ou JDBC). Les moteurs de lecture (engine-read-*) ne doivent jamais importer pocoma_write ni engine-write-*.
- **Pourquoi (justification téléologique)** : Empêcher le couplage accidentel entre WRITE et READ, préserver la testabilité unitaire pure du domaine et satisfaire le graphe exact de 187 arêtes vérifié par architecture-tests.
- **À FAIRE (dans l'esprit du code)** :
  - Placer tout nouvel algorithme métier pur (ex. calcul déterministe de propositions de remboursement à partir d'un PotBalance) dans domain-pot, l'orchestration de lecture dans engine-read-pot et l'exposition HTTP dans supra-web-read.
  - Lancer ./mvnw -pl architecture-tests -am test uniquement si une dépendance Maven ou une frontière de module change.
- **À PROSCRIRE (source de dette / violation)** :
  - Ne jamais placer de logique métier de calcul directement dans un contrôleur Spring de supra-web-read.
  - Ne jamais ajouter une dépendance directe de runtime-web-read vers infra-postgres-write.
- **Éléments SRM associés** : `GRT-database-privilege-and-runtime-isolation` (Isolation stricte des privilèges SQL et absence d'accès direct de la façade HTTP READ à pocoma_write), `IMP-MOD-architecture-tests` (Module Maven architecture-tests), `IMP-MOD-domain-pot` (Module Maven domain-pot)
- **Ancrage dépôt** : `docs/architecture/modules.md`:1-58

## 2. Modèle Domaine, Types et Arithmétique

### `CNV-exact-rational-no-floats` — Arithmétique rationnelle exacte (Fraction / BigInteger) — Interdiction des flottants et de BigDecimal en calcul
- **Statut** : `EXPLICITE — Spécifié normativement`
- **Périmètres concernés** : `domain-pot`, `engine-write-pot`, `engine-materialize-pot`, `engine-read-pot`, `supra-web-read`
- **Règle impérative** : Tout calcul financier, de part, de solde ou de proposition de règlement doit opérer exclusivement sur Fraction(BigInteger, BigInteger) canonique réduite par PGCD. Interdiction d'utiliser float, double ou des calculs intermédiaires BigDecimal (BigDecimal n'est toléré qu'au parsing lexical d'entrée).
- **Pourquoi (justification téléologique)** : Préserver l'invariant de somme nulle exacte (0/1) sans erreur d'arrondi ni dérive entre WRITE, matérialisation incrémentale N-M et READ.
- **À FAIRE (dans l'esprit du code)** :
  - Utiliser Fraction.ZERO, Fraction.add/subtract/multiply/divide et vérifier sum == 0/1 à la construction des résultats.
  - Si un règlement en unités monétaires est un jour introduit, expliciter sa règle de distribution des restes sans altérer la position rationnelle canonique.
- **À PROSCRIRE (source de dette / violation)** :
  - Ne jamais convertir une Fraction en double ou BigDecimal arrondi avant d'exécuter un algorithme de compensation de soldes.
  - Ne jamais supposer qu'un BigInteger de solde tient sur 64 bits (long).
- **Éléments SRM associés** : `GRT-exact-rational-zero-sum-balance` (Exactitude rationnelle sans arrondi et somme exactement nulle des soldes comptables (DOM-03)), `DSN-exact-rational-accounting` (Arithmétique rationnelle canonique BigInteger sans flottants et partage distributif pondéré), `IMP-CLS-fraction-amount-weight` (Types arithmétiques rationnels exacts Fraction, Amount et Weight)
- **Ancrage dépôt** : `app/domain-pot/src/main/java/com/kartaguez/pocoma/domain/pot/value/Fraction.java`:7-58

### `CNV-deterministic-canonical-ordering` — Déterminisme absolu et ordonnancement canonique des sorties (UUID / ShareholderId)
- **Statut** : `IMPLICITE — Idiome du code à préserver`
- **Périmètres concernés** : `domain-pot`, `domain-projection`, `engine-read-pot`
- **Règle impérative** : Toutes les collections exposées, encodées en binaire SHA-256 ou utilisées dans des algorithmes de calcul doivent être triées selon un ordre total déterministe (SubobjectKey.compareUuid / ordre canonique des ShareholderId) afin d'éliminer toute dépendance à l'ordre d'itération des HashMap.
- **Pourquoi (justification téléologique)** : Garantir la reproductibilité exacte des résultats, la déduplication binaire SHA-256 et la stabilité des tests et des réponses API (critique pour un algorithme de propositions de remboursement qui possède souvent plusieurs solutions optimales équivalentes).
- **À FAIRE (dans l'esprit du code)** :
  - Trier systématiquement débiteurs et créanciers par montant puis par ShareholderId (compareUuid) dans tout algorithme de règlement pour garantir une sortie unique déterministe.
- **À PROSCRIRE (source de dette / violation)** :
  - Ne jamais itérer directement sur un HashMap/HashSet non trié pour produire une liste de virements de remboursement.
- **Éléments SRM associés** : `IMP-CLS-pot-balance-calculator` (Calculateur exact de positions nettes PotBalanceCalculator), `IMP-CLS-read-facade-security` (Façade HTTP READ (HttpSecurityConfiguration, ReadMaintenanceFilter, ReadTransport, ReadExecution, ReadPot))
- **Ancrage dépôt** : `app/engine-read-pot/src/main/java/com/kartaguez/pocoma/engine/read/pot/ReadPot.java`:240-250

## 3. Persistance, Transactions et Autorité des Données

### `CNV-pure-jdbc-explicit-transactions-no-jpa` — Pure JDBC sans JPA/Hibernate — Transactions physiques explicites via SpringAttemptTransactions
- **Statut** : `EXPLICITE — Gardé par test automatisé`
- **Périmètres concernés** : `infra-tx-spring`, `infra-postgres-write`, `infra-postgres-read`, `engine-read-pot`
- **Règle impérative** : Toute persistance passe par JdbcTemplate / SQL explicite avec transactions physiques encapsulées dans SpringAttemptTransactions (nested transactions interdites, OSIV/Flyway runtime désactivés sur HTTP). Les lectures READ composées s'exécutent dans un unique snapshot REPEATABLE_READ.
- **Pourquoi (justification téléologique)** : Maîtriser exactement l'ordre des verrous SQL, la sémantique de clock_timestamp() post-attente et l'absence de requêtes cachées.
- **À FAIRE (dans l'esprit du code)** :
  - Composer toute nouvelle lecture dérivée de PotBalance(V) dans le même RecoveryReadContext / snapshot REPEATABLE_READ que ReadPot.
  - Ne jamais ouvrir de connexion SQL vers pocoma_write depuis http-read.
- **À PROSCRIRE (source de dette / violation)** :
  - Ne jamais introduire JPA/Hibernate ni effectuer plusieurs transactions séparées qui risqueraient de mélanger deux versions V et V+1 d'un Pot.
- **Éléments SRM associés** : `GRT-single-version-read-completeness-no-mixing` (Cohérence mono-version stricte et complétude sans troncature des lectures READ de Pot (READ-01 / S-02)), `DSN-snapshot-intra-query-read-coherence` (Cohérence intra-requête READ par snapshot REPEATABLE_READ unique, vérification croisée PotVersion/PotBalance et double sémaphore Q=8), `IMP-CLS-spring-attempt-transactions` (Garde transactionnel SpringAttemptTransactions)
- **Ancrage dépôt** : `app/engine-read-pot/src/main/java/com/kartaguez/pocoma/engine/read/pot/ReadPot.java`:61-91

## 4. Asynchronisme, Concurrence et Cohérence de Lecture

### `CNV-postgres-sole-authority-nats-volatile-only` — PostgreSQL seule autorité — Core NATS strictement limité aux indices volatils 0-octet post-COMMIT
- **Statut** : `EXPLICITE — Spécifié normativement`
- **Périmètres concernés** : `infra-wakeup-nats`, `compose-web-write-postgres`, `supra-polling-consumption`
- **Règle impérative** : Aucune donnée métier, aucun état de disponibilité ni aucune garantie de livraison ne doit dépendre de Core NATS. Toute notification NATS est émise après COMMIT SQL, sans charge utile (0 octet), protégée par try/catch et doublée par le polling permanent PostgreSQL.
- **Pourquoi (justification téléologique)** : Préserver la complétude à 100 % en cas de panne totale du broker (mode DEGRADED 20 ms / NOOP) et éviter tout split-brain entre base et messagerie.
- **À FAIRE (dans l'esprit du code)** :
  - Traiter Core NATS uniquement comme ACCELERATING_OPTIMIZATION.
- **À PROSCRIRE (source de dette / violation)** :
  - Ne jamais activer JetStream ni transporter des payloads métier ou des versions de Pot dans des messages NATS.
- **Éléments SRM associés** : `DSN-nats-ephemeral-wakeup` (Réveil événementiel post-COMMIT Core NATS 0 octet coalisé avec repli permanent sur polling SQL), `GRT-eventual-projection-freshness-and-slo` (Fraîcheur éventuelle des projections READ et objectifs conditionnels de latence bout en bout (PERF-01 / C-03 / OPS-01))
- **Ancrage dépôt** : `app/compose-web-write-postgres/src/main/java/com/kartaguez/pocoma/compose/web/write/AdmissionHttpConfiguration.java`:298-333

### `CNV-two-tier-sql-fencing-and-no-silent-fallback` — Fencing SQL à deux étages (30s découverte / 60s protectFinal) et refus du fallback silencieux sur corruption READ
- **Statut** : `IMPLICITE — Idiome du code à préserver`
- **Périmètres concernés** : `infra-postgres-core`, `engine-materialize-pot`, `orchestrator-consumption`
- **Règle impérative** : Toute écriture d'effet asynchrone doit être encadrée par JdbcConsumptionSlotStore.protectFinal (FOR UPDATE + clock_timestamp() post-attente) puis deleteProtected dans la même transaction physique. Côté READ, une corruption d'agrégat ou d'empreinte SHA-256 doit échouer bruyamment (exception/quarantaine), jamais basculer silencieusement sur un recalcul masquant la corruption.
- **Pourquoi (justification téléologique)** : Éliminer le split-brain sous pause GC (CE-02) et rendre immédiatement détectable toute corruption physique dans pocoma_read.
- **À FAIRE (dans l'esprit du code)** :
  - Vérifier explicitement l'identité des clés et la cohérence des versions (verifyMainViewHeaderAndBalance, verifyBalanceKeys) dans toute nouvelle projection ou lecture.
- **À PROSCRIRE (source de dette / violation)** :
  - Ne jamais avaler une IllegalStateException de corruption READ pour relancer silencieusement un calcul complet.
- **Éléments SRM associés** : `DSN-two-tier-lease-and-slot-fencing` (Protocole à deux niveaux de baux SQL (partition 30s + claim de slot 60s) avec fencing strict à l'horloge PostgreSQL), `GRT-partition-lease-and-slot-claim-fencing` (Enrôlement sans perte, fencing strict des baux de partition et des claims de slots, et quarantaine isolée après N échecs (CON-01..05)), `GRT-incremental-full-projection-equivalence` (Équivalence exacte entre matérialisation incrémentale (PotBalanceAggregate / Radix-16) et reconstruction complète depuis WRITE)
- **Ancrage dépôt** : `app/infra-postgres-core/src/main/java/com/kartaguez/pocoma/infra/postgres/core/consumption/JdbcConsumptionSlotStore.java`:293-336

## 5. Sécurité, Identification et Confidentialité

### `CNV-opaque-404-and-pre-semaphore-validation` — Opacité sécuritaire 404 uniforme, no-store, non-exposition de PocomaUserId et validation avant sémaphore
- **Statut** : `EXPLICITE — Gardé par test automatisé`
- **Périmètres concernés** : `supra-web-read`, `engine-read-pot`, `infra-security-spring`
- **Règle impérative** : Toute requête READ non autorisée, portant un BindingToken invalide ou visant une ressource inexistante doit renvoyer une réponse 404 NOT_FOUND octet-près uniforme (<= 1024 octets, Cache-Control: no-store) sans jamais sérialiser PocomaUserId. La validation des entrées et du JWT s'effectue AVANT d'acquérir les sémaphores Q_http / Q_sql.
- **Pourquoi (justification téléologique)** : Empêcher les oracles d'existence de Pots ou d'utilisateurs et protéger le pool de concurrence de http-read contre les requêtes invalides.
- **À FAIRE (dans l'esprit du code)** :
  - Pour tout nouvel endpoint READ Pot (ex. propositions de remboursement), passer par le même contrôle d'identité/binding + authorizedUserIds().contains(user) que ReadPot avant toute exposition.
  - Prendre garde à l'ordre des vérifications 404 vs 503 NotReady (CE-01) : ne jamais divulguer l'existence d'un Pot à un non-membre en renvoyant 503.
- **À PROSCRIRE (source de dette / violation)** :
  - Ne jamais renvoyer 403 Forbidden ou 503 NotReady à un appelant dont l'autorisation sur le Pot n'a pas encore été établie.
  - Ne jamais exposer PocomaUserId dans un DTO JSON de réponse (utiliser ShareholderId).
- **Éléments SRM associés** : `GRT-opaque-404-non-disclosure-and-secret-confidentiality` (Masquage opaque 404 anti-oracle et non-divulgation des identifiants internes et secrets (SEC-01 / AUD-V3-010 / AUD-V3-011)), `DSN-dual-credential-opaque-visibility` (Autorisation à double facteur (JWT OIDC + X-Pocoma-Binding-Token) et opacité HTTP 404 uniforme), `FND-cross-projection-404-on-new-pot-or-newly-joined-member` (Incohérence causale inter-projections : HTTP 404 (au lieu de 503) après CommandResult=CHANGED sur création de Pot ou adhésion par invitation)
- **Ancrage dépôt** : `app/engine-read-pot/src/main/java/com/kartaguez/pocoma/engine/read/pot/ReadPot.java`:43-78

## 6. Assemblage Runtime, Budgets Ressources et Configuration

### `CNV-no-spring-component-scan-explicit-compose` — Zéro Component Scan Spring — Assemblage explicite en compose-* et garde Preflight
- **Statut** : `EXPLICITE — Gardé par test automatisé`
- **Périmètres concernés** : `compose-*`, `runtime-*`, `supra-web-write`, `supra-web-read`
- **Règle impérative** : Les runtimes V3 désactivent tout scan automatique Spring (scanBasePackages='...empty') et assemblent explicitement leurs beans dans les modules compose-* via @Configuration(proxyBeanMethods = false) et @Profile. Des BeanFactoryPostProcessor (Preflight) rejettent au démarrage tout bean étranger au profil actif.
- **Pourquoi (justification téléologique)** : Garantir l'isolation physique des 5 runtimes T1A (pas de pool WRITE ni de worker instancié sur http-read, pas de contrôleur READ sur http-write).
- **À FAIRE (dans l'esprit du code)** :
  - Déclarer tout nouveau service ou contrôleur via une méthode @Bean explicite dans le module compose-* approprié (ex. compose-web-read-postgres).
  - Garder les classes d'engine-* sans annotation Spring (@Service/@Component interdits dans domain-* et engine-*).
- **À PROSCRIRE (source de dette / violation)** :
  - Ne jamais annoter une classe de domain-pot ou engine-read-pot avec @Service ou @Component en comptant sur le component scan.
- **Éléments SRM associés** : `GRT-database-privilege-and-runtime-isolation` (Isolation stricte des privilèges SQL et absence d'accès direct de la façade HTTP READ à pocoma_write), `IMP-MOD-compose-web-read-postgres` (Module Maven compose-web-read-postgres), `IMP-MOD-compose-web-write-postgres` (Module Maven compose-web-write-postgres)
- **Ancrage dépôt** : `app/compose-web-write-postgres/src/main/java/com/kartaguez/pocoma/compose/web/write/AdmissionHttpConfiguration.java`:48-135

### `CNV-bounded-read-response-budget-and-memory` — Contrôle conservateur du budget mémoire de sérialisation (ReadPot.fits) avant réponse HTTP
- **Statut** : `IMPLICITE — Idiome du code à préserver`
- **Périmètres concernés** : `engine-read-pot`, `contract-read-query`, `supra-web-read`
- **Règle impérative** : Toute nouvelle charge utile READ contenant des fractions arbitraires ou des listes proportionnelles au nombre de participants/dépenses doit passer par un contrôle conservateur de budget (ReadPot.Budget / ReadLimits.responseBudget()) avant sérialisation JSON afin de prévenir l'OOM sous -Xmx512m et Q=8.
- **Pourquoi (justification téléologique)** : Les fractions BigInteger peuvent croître arbitrairement (CE-04) et http-read déploie Q=8 sous -Xmx512m (non encore testé en intégration au-delà de Q=2, BLIND-02).
- **À FAIRE (dans l'esprit du code)** :
  - Étendre ReadPot.fits(Object) / Budget pour facturer chaque virement proposé (payerId, payeeId, Fraction amount) sur limits.responseBudget(), en renvoyant Unavailable (503) en cas de dépassement.
- **À PROSCRIRE (source de dette / violation)** :
  - Ne jamais sérialiser sans borne une liste de transferts rationnels potentiellement volumineux dans supra-web-read.
- **Éléments SRM associés** : `GRT-single-version-read-completeness-no-mixing` (Cohérence mono-version stricte et complétude sans troncature des lectures READ de Pot (READ-01 / S-02)), `THR-bigint-rational-growth-and-quarantine-stall` (Croissance non bornée des dénominateurs BigInteger sur de grands Pots et blocage silencieux par mise en quarantaine d'un slot), `FND-tautological-wakeup-test-and-q8-memory-proof-gap` (Angles morts probatoires critiques : test unitaire Wakeup tautologique (BLIND-01) et quota mémoire Q=8 non testé en intégration (BLIND-02))
- **Ancrage dépôt** : `app/engine-read-pot/src/main/java/com/kartaguez/pocoma/engine/read/pot/ReadPot.java`:282-352

## 7. Politique de Vérification et Discipline de Test

### `CNV-closed-set-contract-registries` — Mise à jour obligatoire des tests de registre fermé (routes HTTP, catalogue modules, campagnes)
- **Statut** : `EXPLICITE — Gardé par test automatisé`
- **Périmètres concernés** : `supra-web-read`, `supra-web-write`, `runtime-web-read`, `runtime-monolith`, `scripts/testing`
- **Règle impérative** : Toute ajout/suppression de route HTTP /api/v3 doit impérativement mettre à jour la liste fermée expectedRoutes dans HttpCompositionPostgresTest (runtime-web-read) ET dans MonolithHttpCompositionPostgresTest (runtime-monolith), et exécuter MonolithHttpCompositionPostgresTest avec -am.
- **Pourquoi (justification téléologique)** : Empêcher toute exposition silencieuse de surface HTTP non gouvernée et éviter les régressions sur le profil Monolith hors tranche WEB.
- **À FAIRE (dans l'esprit du code)** :
  - Mettre à jour expectedRoutes dans HttpCompositionPostgresTest et MonolithHttpCompositionPostgresTest dès qu'un @GetMapping/@PostMapping est ajouté.
  - Exécuter ./mvnw -pl runtime-monolith -am -Dtest=MonolithHttpCompositionPostgresTest -Dsurefire.failIfNoSpecifiedTests=false test.
- **À PROSCRIRE (source de dette / violation)** :
  - Ne jamais clore une évolution ajoutant une route HTTP sans vérifier MonolithHttpCompositionPostgresTest.
- **Éléments SRM associés** : `EVD-GUARD-http-route-and-campaign-registries` (Tests de registre fermé des routes HTTP (/api/v3) et campagnes de vérification), `IMP-MOD-supra-web-read` (Module Maven supra-web-read), `IMP-MOD-runtime-monolith` (Module Maven runtime-monolith)
- **Ancrage dépôt** : `app/runtime-monolith/src/test/java/com/kartaguez/pocoma/MonolithHttpCompositionPostgresTest.java`:1-115

### `CNV-slice-verification-policy-and-non-tautological-tests` — Politique de vérification par tranches canoniques et interdiction des tests tautologiques
- **Statut** : `EXPLICITE — Spécifié normativement`
- **Périmètres concernés** : `app/`, `docs/guides/`, `docs/reference/`, `docs/v3/`
- **Règle impérative** : Déclarer avant implémentation la tranche canonique impactée (WEB, COMMAND, PROJECTION, FOUNDATION) selon docs/testing/Reactor_Verification_Policy.md ; ne pas lancer le réacteur complet ./mvnw test par défaut ; ne lancer architecture-tests que si une dépendance/frontière change. Tout test doit exercer directement la classe de production (et non une lambda locale recopiée comme BLIND-01) et synchroniser guides/specs en cas de changement de comportement.
- **Pourquoi (justification téléologique)** : Maintenir des preuves rapides, localisées et véritablement falsifiables tout en empêchant la dérive documentaire constatée sur queries.md / api.md / commands.md.
- **À FAIRE (dans l'esprit du code)** :
  - Pour une évolution purement domaine + lecture HTTP, déclarer Primary slice: WEB (./mvnw -pl runtime-web-write,runtime-web-read -am test) + tests unitaires ciblés domain-pot / engine-read-pot.
  - Mettre à jour docs/guides/queries.md et docs/reference/api.md dans le même lot dès qu'un contrat HTTP (503 vs 404 ou nouvel endpoint) évolue.
- **À PROSCRIRE (source de dette / violation)** :
  - Ne jamais valider une évolution en lançant aveuglément ./mvnw test sans déclaration de tranche préalable.
  - Ne jamais écrire un test unitaire qui réimplémente localement la logique testée au lieu d'invoquer le bean/moteur réel.
- **Éléments SRM associés** : `FND-tautological-wakeup-test-and-q8-memory-proof-gap` (Angles morts probatoires critiques : test unitaire Wakeup tautologique (BLIND-01) et quota mémoire Q=8 non testé en intégration (BLIND-02)), `FND-t3-contradiction-minversion-503-vs-404` (Contradiction interne à T3 sur le code HTTP (503 vs 404) lorsque minVersion n'est pas encore atteinte pour un lecteur autorisé)
- **Ancrage dépôt** : `docs/testing/Reactor_Verification_Policy.md`:1-115
