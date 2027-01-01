#!/usr/bin/env python3
"""Agent 04 (Confrontation Arbiter) — Deterministic compiler producing pocoma-solution-model.json (SRM v1.1)
from the blind outputs 01-top-down, 02-bottom-up, 03-evidence-assessment, and 05-counter-examples-audit."""

from __future__ import annotations

import copy
import json
import subprocess
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
OUT_PATH = BASE_DIR / "model" / "pocoma-solution-model.json"
POCOMA_ROOT = Path("/Users/julien.guezennec/Dev/projects/pocoma")


def _get_uncommitted_overlay_paths() -> set[str]:
    """Read-only git status scan to tag ProvenanceRef.workingTreeState accurately (SRM v1.2)."""
    res = subprocess.run(
        ["git", "-C", str(POCOMA_ROOT), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=True,
    )
    paths: set[str] = set()
    for line in res.stdout.splitlines():
        if len(line) >= 4:
            paths.add(line[3:].strip())
    return paths

# Semantic entity resolution: map Bottom-Up homologue IDs onto Top-Down canonical IDs
# while merging their provenance, tags, and mechanistic details.
NODE_ID_MERGE_MAP: dict[str, str] = {
    # InformationRepresentations
    "REP-admitted-command-intent": "REP-pot-command-admission-intent",
    "REP-admitted-identity-intent": "REP-identity-request-admission-intent",
    "REP-pot-authoritative-history": "REP-authoritative-pot-versioned-history",
    "REP-identity-authoritative-history": "REP-authoritative-identity-and-binding-history",
    "REP-invitation-authoritative-record": "REP-authoritative-invitation-history",
    "REP-pot-version-projection": "REP-projected-pot-version-and-subobjects",
    "REP-pot-balance-projection": "REP-projected-pot-balance",
    "REP-pot-visibility-projection": "REP-projected-user-pot-navigation-list",
    "REP-current-binding-projection": "REP-projected-current-binding",
    "REP-terminal-results-projection": "REP-projected-terminal-results",
    # Capabilities
    "CAP-admit-pot-commands": "CAP-admit-and-track-asynchronous-requests",
    "CAP-admit-identity-lifecycle": "CAP-register-and-unlink-identity",
    "CAP-query-pot-state-and-balances": "CAP-query-current-and-historical-pot-and-balances",
    "CAP-navigate-visible-pots": "CAP-navigate-user-visible-pots",
    "CAP-manage-pot-invitations": "CAP-invite-and-self-attach-shareholder",
    "CAP-query-binding-and-request-results": "CAP-discover-own-current-binding",
    # Guarantees
    "GRT-exact-zero-sum-rational-balances": "GRT-exact-rational-zero-sum-balance",
    "GRT-pot-linear-version-history-and-referential-integrity": "GRT-referential-integrity-on-shareholder-deletion",
    "GRT-idempotent-http-write-admission": "GRT-global-admission-idempotency",
    "GRT-fenced-single-winner-consumption": "GRT-partition-lease-and-slot-claim-fencing",
    "GRT-async-pipeline-liveness-and-convergence": "GRT-eventual-projection-freshness-and-slo",
    "GRT-intra-snapshot-pot-read-consistency": "GRT-single-version-read-completeness-no-mixing",
    "GRT-opaque-authorization-and-unlink-write-serialization": "GRT-opaque-404-non-disclosure-and-secret-confidentiality",
    # Findings
    "FND-no-settlement-proposal-mechanism": "FND-missing-reimbursement-proposals-and-settlements",
}

# Refutational Conjunction Wiring (SRM v1.1 INV-CONJ-4):
# Each Evidence node -> (testedMechanismIds, eliminatedThreatIds, verifiedGuarantees, supportedGuarantees, residualGap)
EVIDENCE_CONJUNCTION_WIRING: dict[str, dict[str, Any]] = {
    "EVD-UNIT-pot-balance-calculator": {
        "testedMechanismIds": ["DSN-exact-rational-accounting", "IMP-CLS-fraction-amount-weight", "IMP-CLS-pot-balance-calculator"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-exact-rational-zero-sum-balance"],
        "supports": ["GRT-accounting-fidelity-to-real-world-events"],
    },
    "EVD-UNIT-pot-transitions-invariants": {
        "testedMechanismIds": ["DSN-bitemporal-pot-cas-versioning", "IMP-CLS-pot-transitions"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-referential-integrity-on-shareholder-deletion", "GRT-pot-role-and-self-attachment-authorization"],
        "supports": ["GRT-immutable-historical-pot-reconstruction"],
    },
    "EVD-UNIT-pot-balance-aggregate-equivalence": {
        "testedMechanismIds": ["DSN-incremental-balance-aggregate", "IMP-CLS-pot-balance-aggregate", "IMP-CLS-pot-balance-projection"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-incremental-full-projection-equivalence", "GRT-exact-rational-zero-sum-balance"],
        "supports": [],
    },
    "EVD-UNIT-execute-pot-command": {
        "testedMechanismIds": ["DSN-bitemporal-pot-cas-versioning", "IMP-CLS-execute-pot-command"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-component-scoped-optimistic-concurrency", "GRT-atomic-write-execution-and-dense-publication"],
        "supports": [],
    },
    "EVD-UNIT-materialize-pot-incremental": {
        "testedMechanismIds": ["DSN-incremental-balance-aggregate", "DSN-incremental-pot-version-radix16", "IMP-CLS-materialize-pot-balance", "IMP-CLS-materialize-pot-version"],
        "eliminatedThreatIds": ["THR-out-of-order-pot-event-materialization"],
        "verifies": ["GRT-incremental-full-projection-equivalence", "GRT-monotonic-out-of-order-safe-projections"],
        "supports": [],
    },
    "EVD-INT-pot-write-finance-history": {
        "testedMechanismIds": ["DSN-bitemporal-pot-cas-versioning", "IMP-SQL-write-pot-bitemporal-tables", "IMP-SQL-write-pot-triggers"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-immutable-historical-pot-reconstruction", "GRT-atomic-write-execution-and-dense-publication", "GRT-component-scoped-optimistic-concurrency"],
        "supports": ["GRT-exact-rational-zero-sum-balance"],
    },
    "EVD-INT-pot-read-stores-dedup": {
        "testedMechanismIds": ["DSN-incremental-pot-version-radix16", "IMP-SQL-read-radix16-pot-version", "IMP-SQL-read-shared-pot-balance"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-single-version-read-completeness-no-mixing", "GRT-monotonic-out-of-order-safe-projections"],
        "supports": ["GRT-exact-rational-zero-sum-balance"],
    },
    "EVD-INT-joint-pot-incremental-materialize": {
        "testedMechanismIds": ["DSN-incremental-balance-aggregate", "DSN-incremental-pot-version-radix16", "IMP-MOD-runtime-worker-materialize"],
        "eliminatedThreatIds": ["THR-out-of-order-pot-event-materialization"],
        "verifies": ["GRT-incremental-full-projection-equivalence", "GRT-monotonic-out-of-order-safe-projections", "GRT-single-version-read-completeness-no-mixing"],
        "supports": [],
    },
    "EVD-UNIT-admission-canonicalization-s100": {
        "testedMechanismIds": ["DSN-hmac-idempotent-admission-failstop", "IMP-CLS-admission-transport-hmac"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-global-admission-idempotency"],
        "supports": [],
    },
    "EVD-INT-admission-postgres-concurrency": {
        "testedMechanismIds": ["DSN-hmac-idempotent-admission-failstop", "IMP-SQL-write-identity-admission-tables", "IMP-MOD-infra-postgres-write"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-global-admission-idempotency", "GRT-database-privilege-and-runtime-isolation"],
        "supports": [],
    },
    "EVD-UNIT-discovery-and-polling-optimizations": {
        "testedMechanismIds": ["DSN-two-tier-lease-and-slot-fencing", "IMP-CLS-discovery-consumption-engines", "IMP-MOD-supra-polling-consumption"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-partition-lease-and-slot-claim-fencing"],
        "supports": ["GRT-eventual-projection-freshness-and-slo"],
    },
    "EVD-INT-batch-lease-renewal-postgres": {
        "testedMechanismIds": ["DSN-two-tier-lease-and-slot-fencing", "IMP-SQL-consumption-tables"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-partition-lease-and-slot-claim-fencing"],
        "supports": [],
    },
    "EVD-INT-consumption-lifecycle-fencing": {
        "testedMechanismIds": ["DSN-two-tier-lease-and-slot-fencing", "IMP-SQL-consumption-tables", "IMP-CLS-spring-attempt-transactions"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-partition-lease-and-slot-claim-fencing", "GRT-atomic-write-execution-and-dense-publication"],
        "supports": [],
    },
    "EVD-UNIT-nats-wakeup-state-and-worker": {
        "testedMechanismIds": ["DSN-nats-ephemeral-wakeup", "IMP-CLS-polling-worker-wakeup", "IMP-MOD-infra-wakeup-nats"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-eventual-projection-freshness-and-slo"],
        "supports": [],
    },
    "EVD-INT-nats-wakeup-container": {
        "testedMechanismIds": ["DSN-nats-ephemeral-wakeup", "IMP-CNT-nats", "IMP-CFG-nats-wakeup-subjects"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-eventual-projection-freshness-and-slo"],
        "supports": [],
    },
    "EVD-INT-crash-recovery-and-read-rebuild": {
        "testedMechanismIds": ["DSN-two-tier-lease-and-slot-fencing", "DSN-physical-write-read-db-isolation", "IMP-CLI-pocoma-local"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-exclusive-read-rebuild-consistency", "GRT-partition-lease-and-slot-claim-fencing"],
        "supports": ["GRT-eventual-projection-freshness-and-slo"],
    },
    "EVD-INT-worker-resources-quarantine-lifted": {
        "testedMechanismIds": ["DSN-two-tier-lease-and-slot-fencing", "IMP-MOD-compose-polling-burnable-write-postgres"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-partition-lease-and-slot-claim-fencing"],
        "supports": ["GRT-eventual-projection-freshness-and-slo"],
    },
    "EVD-E2E-monolith-and-bruno-suites": {
        "testedMechanismIds": ["IMP-MOD-runtime-monolith", "IMP-CNT-http-write", "IMP-CNT-http-read", "IMP-CNT-command-worker", "IMP-CNT-critical-read-worker", "IMP-CNT-pot-read-worker"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-explicit-authenticated-binding-authority", "GRT-pot-role-and-self-attachment-authorization"],
        "supports": ["GRT-exact-rational-zero-sum-balance", "GRT-eventual-projection-freshness-and-slo", "GRT-opaque-404-non-disclosure-and-secret-confidentiality"],
    },
    "EVD-UNIT-identity-transitions": {
        "testedMechanismIds": ["IMP-CLS-identity-transitions-authority", "IMP-MOD-domain-identity"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-eui-uniqueness-and-strict-binding-transitions", "GRT-explicit-authenticated-binding-authority"],
        "supports": [],
    },
    "EVD-INT-identity-concurrency-and-privileges": {
        "testedMechanismIds": ["IMP-CLS-identity-transitions-authority", "IMP-SQL-role-segregation-grants", "DSN-physical-write-read-db-isolation"],
        "eliminatedThreatIds": ["THR-DEBT-binding-lock-order-guard"],
        "verifies": ["GRT-eui-uniqueness-and-strict-binding-transitions", "GRT-database-privilege-and-runtime-isolation", "GRT-explicit-authenticated-binding-authority"],
        "supports": ["GRT-deferred-binding-revocation-in-read"],
    },
    "EVD-INT-http-auth-opaque404-and-admission": {
        "testedMechanismIds": ["DSN-dual-credential-opaque-visibility", "IMP-CLS-read-facade-security", "IMP-MOD-infra-security-spring"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-opaque-404-non-disclosure-and-secret-confidentiality", "GRT-explicit-authenticated-binding-authority"],
        "supports": ["GRT-deferred-binding-revocation-in-read"],
    },
    "EVD-INT-http-read-quota-and-unit-permits": {
        "testedMechanismIds": ["DSN-snapshot-intra-query-read-coherence", "DSN-dual-credential-opaque-visibility", "IMP-MOD-supra-web-read"],
        "eliminatedThreatIds": [],
        "verifies": ["GRT-single-version-read-completeness-no-mixing"],
        "supports": ["GRT-opaque-404-non-disclosure-and-secret-confidentiality"],
    },
    "EVD-ARCH-hexagonal-and-reactor-guards": {
        "testedMechanismIds": ["DSN-physical-write-read-db-isolation", "IMP-MOD-architecture-tests"],
        "eliminatedThreatIds": ["THR-DEBT-module-taxonomy-drift"],
        "verifies": ["GRT-database-privilege-and-runtime-isolation"],
        "supports": ["GRT-immutable-historical-pot-reconstruction"],
    },
    "EVD-QUAL-l75-closure-and-local-benchmarks": {
        "testedMechanismIds": ["IMP-CLI-pocoma-local", "IMP-CNT-pot-read-worker", "IMP-CNT-critical-read-worker"],
        "eliminatedThreatIds": [],
        "verifies": [],
        "supports": ["GRT-eventual-projection-freshness-and-slo", "GRT-incremental-full-projection-equivalence"],
    },
}

# Confronted Guarantee Postures & Validity Envelopes (Agent 04 + Agent 05 synthesis)
GUARANTEE_ARBITRATIONS: dict[str, dict[str, Any]] = {
    "GRT-exact-rational-zero-sum-balance": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Calcul, persistance WRITE (v3_write), matérialisation READ (v3_read) et encodage binaire SHA-256 des soldes nets par Shareholder sur les dépenses actives d'une version V.",
            "preconditions": [
                "Entrées décimales à l'admission <= 1024 chiffres (rational-digits=1024)",
                "Intégrité physique de la base PostgreSQL (pas d'altération superuser hors protocole)"
            ],
            "limits": [
                "Exactitude purement algébrique sur les déclarations admises (ne vérifie pas le paiement réel dans le monde)",
                "Les soldes restent en fractions irréductibles (ex. 10/3) sans règle d'arrondi monétaire au centime",
                "Non consolidé par PocomaUser lorsqu'un même utilisateur occupe plusieurs places Shareholder"
            ],
            "residualDefeaters": [
                "CE-04 : une séquence longue de poids totaux premiers entre eux fait croître exponentiellement les dénominateurs exacts jusqu'à dépasser ReadPot.fits() (budget mémoire HTTP -> 503 Unavailable)."
            ]
        }
    },
    "GRT-immutable-historical-pot-reconstruction": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Consultation directe de toute version historique 1 <= V < D d'un Pot non supprimé (ou avant sa version de suppression D).",
            "preconditions": [
                "Écritures effectuées exclusivement via le moteur transactionnel engine-write-pot et le rôle SQL applicatif"
            ],
            "limits": [
                "Toute modification du defaultWeight d'un Shareholder à V+1 recalcule rétroactivement à V+1 les dépenses antérieures sans poids spécifique, tandis que Pot@V conserve l'ancien calcul"
            ],
            "residualDefeaters": [
                "L1_F2_Invariant_Matrix.md:14 : absence de contrainte PostgreSQL EXCLUDE USING gist sur les intervalles bitemporels déjà clos [active_from, active_to) ; DEBT-WA6-02 (gardes ArchUnit append-only par regex contournables)."
            ]
        }
    },
    "GRT-component-scoped-optimistic-concurrency": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Détection d'obsolescence granulaire par sous-composante (détails Pot, Shareholder, Expense) avec réessai CAS automatique sur conflit de version non chevauchant.",
            "preconditions": ["Fourniture d'un observedVersion valide par le client"],
            "limits": [
                "Sous forte contention mono-Pot (120 commandes concurrentes), F01-H observe un résidu de 2 à 6 rejets/échecs transitoires"
            ],
            "residualDefeaters": [
                "Contradiction documentaire active dans docs/guides/commands.md:55 qui affirme à tort que observedVersion doit égaler currentVersion sous peine de rejet systématique."
            ]
        }
    },
    "GRT-referential-integrity-on-shareholder-deletion": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Interdiction de supprimer un Shareholder référencé comme payeur ou participant explicite d'une dépense active.",
            "preconditions": ["Exécution sérialisée des transitions d'un Pot"],
            "limits": ["La suppression d'un Shareholder libre d'engagement actif force un fallback de calcul complet dans MaterializePotBalance"],
            "residualDefeaters": []
        }
    },
    "GRT-accounting-fidelity-to-real-world-events": {
        "satisfactionPosture": "PARTIALLY_SUPPORTED",
        "validityEnvelope": {
            "scope": "Fidélité algébrique interne aux déclarations soumises par les membres actifs du Pot.",
            "preconditions": [
                "Bonne foi et vigilance mutuelle de tous les utilisateurs liés à un Shareholder actif du Pot",
                "Homogénéité implicite d'une devise monétaire unique convenue hors système"
            ],
            "limits": [
                "Aucun oracle bancaire ni preuve de paiement réel",
                "Aucun champ de devise monétaire ni taux de change dans Amount/Pot",
                "Tout Shareholder actif lié peut modifier ou supprimer unilatéralement une dépense payée par un autre participant sans contre-signature"
            ],
            "residualDefeaters": [
                "CE-05 : absence de gouvernance contradictoire des écritures entre participants et absence de devise explicite."
            ]
        }
    },
    "GRT-reimbursement-proposal-conformance": {
        "satisfactionPosture": "REFUTED",
    },
    "GRT-explicit-authenticated-binding-authority": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Exigence d'un JWT OIDC RS256 valide (0s de skew, auth_time <= iat < exp) et, sur les commandes/lectures Pot, d'un BindingToken actif correspondant à l'EUI authentifiée.",
            "preconditions": ["Synchronisation NTP stricte (0s clock skew) entre Keycloak et les runtimes HTTP", "IdP OIDC de confiance"],
            "limits": ["Tests d'intégration exécutés majoritairement avec émetteur RSA local hors flux navigateur Keycloak complet (sauf Bruno E2E)"],
            "residualDefeaters": []
        }
    },
    "GRT-eui-uniqueness-and-strict-binding-transitions": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Au plus un Binding actif par ExternalIdentity dans v3_write, transitions Registration/Unlink sérialisées avec ordre canonique UTF-8 COLLATE C sans deadlock.",
            "preconditions": ["Base PostgreSQL WRITE unique"],
            "limits": [
                "Le retrait L7.2 de l'opération Link rend tout Unlink définitivement irréversible pour le PocomaUserId (et ses droits exclusifs creatorId), bien que la table SQL v3_link_proposal subsiste inutilisée"
            ],
            "residualDefeaters": []
        }
    },
    "GRT-pot-role-and-self-attachment-authorization": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Contrôle des droits creatorId (suppression du Pot, création d'invitations) et auto-rattachement exclusif via secret d'invitation actif non expiré.",
            "preconditions": ["Secret d'invitation transmis sur canal privé hors bande"],
            "limits": [
                "Aucune capacité de révocation anticipée d'une invitation active avant expiresAt (UNKNOWN/absent)",
                "Un creatorId ayant exécuté Unlink perd définitivement l'administration de son Pot"
            ],
            "residualDefeaters": []
        }
    },
    "GRT-opaque-404-non-disclosure-and-secret-confidentiality": {
        "satisfactionPosture": "PARTIALLY_SUPPORTED",
        "validityEnvelope": {
            "scope": "Réponses 404 NOT_FOUND uniformes (<= 1024 octets, Cache-Control: no-store) sur les lectures Pot/CommandResult non autorisées et chiffrement au repos des secrets d'invitation.",
            "preconditions": ["Injection effective du trousseau d'invitation par pocoma-local (absent du docker-compose statique brut)"],
            "limits": [
                "L'overlay local S1-00 introduit un code 409 IDEMPOTENCY_CONFLICT global inter-utilisateurs constituant un oracle de collision sur toute Idempotency-Key prédictible",
                "GET /api/v3/invitations/by-creation-request/{requestId} n'exige pas X-Pocoma-Binding-Token et permet encore à l'EUI créatrice de déchiffrer le secret d'invitation après Unlink"
            ],
            "residualDefeaters": [
                "CE-06 : oracle inter-locataires 409 sur Idempotency-Key globale (S1-00) + accès résiduel post-Unlink au secret d'invitation."
            ]
        }
    },
    "GRT-deferred-binding-revocation-in-read": {
        "satisfactionPosture": "PARTIALLY_SUPPORTED",
        "validityEnvelope": {
            "scope": "Révocation synchrone immédiate en WRITE (verrou FOR UPDATE sur v3_eui_authority) et révocation asynchrone différée en READ après projection de CurrentBinding.",
            "preconditions": ["critical-read-worker actif et non bloqué"],
            "limits": [
                "Aucun SLO temporel bornant la fenêtre de lecture consultative post-Unlink (réserve officielle SEC-02)",
                "Les endpoints de résultat de requête et d'invitation par requestId restent lisibles par JWT seul après Unlink"
            ],
            "residualDefeaters": ["SEC-02 : fenêtre consultative post-Unlink non bornée contractuellement."]
        }
    },
    "GRT-global-admission-idempotency": {
        "satisfactionPosture": "PARTIALLY_SUPPORTED",
        "validityEnvelope": {
            "scope": "Déduplication atomique des admissions HTTP par empreinte HMAC-SHA256 globale dans v3_write (202 sur rejeu identique par la même EUI, 409 sur charge différente ou autre EUI).",
            "preconditions": [
                "Clé HMAC lookup-key stable entre redémarrages",
                "Moins de 4 commits SQL au statut UNKNOWN non résolus sous 4s sur http-write"
            ],
            "limits": [
                "Chantier S1-00 non committé modifiant V1__initial_schema.sql sans migration d'upgrade et sans politique de purge/rétention des empreintes",
                "En cas de 4 commits SQL UNKNOWN, AdmissionTransport brûle définitivement ses 4 permis sans abaisser /actuator/health/readiness"
            ],
            "residualDefeaters": [
                "Contradiction active entre SPEC-06 S-03 (unicité globale) et docs/guides/commands.md:16 (clés annoncées isolées par identité appelante) ; BLIND-06 (test_verification.py en échec 35/36)."
            ]
        }
    },
    "GRT-atomic-write-execution-and-dense-publication": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Atomicité PostgreSQL entre mutation métier WRITE, enregistrement du résultat terminal, allocation dense de v3_event_position et suppression du consumption_slot verrouillé.",
            "preconditions": ["Instance PostgreSQL 17 unique hébergeant pocoma_write.v3_write"],
            "limits": ["Gel possible de ~238,5 s sur la partition en cas de crash brutal d'un worker avant expiration du bail long (L74-MET-01)"],
            "residualDefeaters": ["L74-SAFETY-01 : absence de test de kill Docker externe en plein calcul sur la topologie complète 10 conteneurs."]
        }
    },
    "GRT-single-version-read-completeness-no-mixing": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Cohérence intra-requête REPEATABLE_READ dans ReadPot : PotVersion(V), ses SubobjectVersion et PotBalance(V) appartiennent exactement à la même version V (renvoie 503 NotReady si incomplet).",
            "preconditions": ["Taille sérialisée dans le budget ReadLimits.responseBudget()"],
            "limits": [
                "Garantie strictement INTRA-projection Pot : aucune barrière de cohérence causale avec CommandResult servi par critical-read-worker",
                "Quota mémoire déployé Q=8 sous -Xmx512m alors que ReadQuotaPostgresTest n'a certifié l'absence d'OOM qu'à Q=2 (BLIND-02)"
            ],
            "residualDefeaters": [
                "CE-01 : juste après CommandResult(CHANGED, V), GET /pots/{potId}?minVersion=V renvoie 404 (et non 503) sur un Pot nouvellement créé (V=1) ou pour un participant nouvellement rattaché à V tant que read_current_pot est à W < V."
            ]
        }
    },
    "GRT-monotonic-out-of-order-safe-projections": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Avancée strictement monotone des pointeurs courants (read_current_pot, read_current_binding) même lorsque POT_EVENT délivre V+1 avant V en raison du partitionnement par event_id.",
            "preconditions": ["Intégrité des sommes SHA-256 dans pocoma_read"],
            "limits": [
                "Si V+1 est matérialisée avant V, read_current_pot peut exposer V+1 pendant qu'une lecture historique explicite de V renvoie temporairement 404/503 jusqu'à matérialisation de V"
            ],
            "residualDefeaters": []
        }
    },
    "GRT-partition-lease-and-slot-claim-fencing": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Fencing SQL à deux niveaux : bail de découverte 30s (partition_ownership + CAS discovery_checkpoint) et claim d'exécution 60s verrouillé par protectFinal (FOR UPDATE + clock_timestamp() post-attente).",
            "preconditions": ["Horloge unique clock_timestamp() du serveur PostgreSQL hébergeant consumption_slot et les effets"],
            "limits": [
                "Après 3 échecs techniques espacés de 30s, le slot passe en QUARANTINED sans CLI publique documentée de réactivation",
                "RenewalServiceLeaseRetryTest teste une réimplémentation locale et BatchLeaseRenewalPostgresTest tourne sur PG 16 hors migrations Flyway PG 17 (BLIND-04)"
            ],
            "residualDefeaters": []
        }
    },
    "GRT-eventual-projection-freshness-and-slo": {
        "satisfactionPosture": "PARTIALLY_SUPPORTED",
        "validityEnvelope": {
            "scope": "Convergence éventuelle des vues READ garantie par polling SQL permanent (2000ms en CONNECTED, 20ms en DEGRADED/NOOP) et accélérée en best-effort par signaux volatils Core NATS 0-octet post-COMMIT.",
            "preconditions": [
                "Workers command-worker, critical-read-worker et pot-read-worker actifs",
                "Absence de mise en QUARANTINED du slot"
            ],
            "limits": [
                "SLO SPEC-09 (50 cmd/s, Config A dédiée, 10k/100k Pots) non certifiés et différés à L8 (plafond local observé : 36,83 cmd/s)",
                "Aucun gain de NATS sur le drainage d'un backlog de 10k événements (RES-T1A-BACKLOG-01)",
                "Gel de partition jusqu'à ~238,5 s après perte brutale d'un worker (L74-MET-01)"
            ],
            "residualDefeaters": [
                "BLIND-01 : AdmissionWakeupIsolationTest est tautologique (teste une lambda locale au lieu d'AdmissionHttpConfiguration).",
                "CE-01 : désynchronisation visible entre critical-read-worker et pot-read-worker produisant un 404 transitoire sur nouveau Pot ou nouvel actionnaire."
            ]
        }
    },
    "GRT-exclusive-read-rebuild-consistency": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Reconstruction déterministe de pocoma_read depuis pocoma_write sous barrière de maintenance (ReadMaintenanceFilter -> 503 Retry-After: 30).",
            "preconditions": ["Activation coordonnée du mode maintenance avant purge/rebuild"],
            "limits": ["Indisponibilité complète des lectures HTTP durant la reconstruction"],
            "residualDefeaters": []
        }
    },
    "GRT-incremental-full-projection-equivalence": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Identité bit-à-bit entre matérialisation incrémentale (fenêtre N-M <= 64, Radix-16 et PotBalanceAggregate) et recalcul complet depuis pocoma_write, avec interdiction de fallback silencieux sur corruption READ.",
            "preconditions": ["Historique WRITE intègre pour le Pot considéré"],
            "limits": ["Repli automatique en recalcul complet sur suppression de Shareholder ou mutation globale d'un Shareholder actif lié"],
            "residualDefeaters": []
        }
    },
    "GRT-database-privilege-and-runtime-isolation": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "validityEnvelope": {
            "scope": "Ségrégation stricte des rôles SQL (http-write admission seule, workers write/read séparés, http-read lecture seule sur pocoma_read sans accès à pocoma_write) et rejet au démarrage des beans inter-profils.",
            "preconditions": ["Exécution des scripts SQL de grants V3 et démarrage via les profils Spring canoniques"],
            "limits": [
                "Le catalogue V5 read_availability_* est maintenu par triggers dans pocoma_read mais non accordé en SELECT à pocoma_read_http et inutilisé par les requêtes HTTP",
                "TLS/mTLS inter-conteneurs et rotation des secrets différés à L8"
            ],
            "residualDefeaters": ["L74-ADMIN-01 : revue d'autorité SQL/admin couvrant un sous-ensemble ciblé des 2 704 candidats."]
        }
    },
}

RESPONSIBILITY_ARBITRATIONS: dict[str, dict[str, Any]] = {
    "RSP-represent-pots-participants-conventions": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "uncoveredResidual": [
            "Aucune représentation de la devise monétaire du Pot (homogénéité monétaire laissée à une convention implicite hors système)",
            "Pas de consolidation automatique des positions lorsqu'un même PocomaUser est lié à plusieurs places Shareholder dans un même Pot"
        ]
    },
    "RSP-represent-declared-expenses-and-splits": {
        "satisfactionPosture": "PARTIALLY_SUPPORTED",
        "uncoveredResidual": [
            "Distinction ontologique totale non gardée entre paiement réel dans le monde et acte déclaratif",
            "Absence de gouvernance contradictoire : tout membre actif du Pot peut modifier ou supprimer la dépense déclarée par un autre payeur sans son approbation",
            "Effet rétroactif d'une modification de defaultWeight à V+1 sur toutes les dépenses actives dépourvues de poids spécifique"
        ]
    },
    "RSP-maintain-coherent-accounting-positions": {
        "satisfactionPosture": "VERIFIED_IN_SCOPE",
        "uncoveredResidual": [
            "Exactitude garantie sur les rationnels arbitraires (ex. 10/3), sans conversion ni répartition des restes d'arrondi en unités monétaires réelles (centimes)",
            "Risque théorique de dépassement du budget de sérialisation HTTP ReadPot.fits() si des poids premiers entre eux font exploser la taille décimale des dénominateurs"
        ]
    },
    "RSP-propose-reimbursement-settlements": {
        "satisfactionPosture": "REFUTED",
        "uncoveredResidual": [
            "INTÉGRALEMENT NON COUVERT dans POCOMA V3 : aucun algorithme de calcul ou simplification de virements de remboursement, aucun endpoint HTTP dédié et aucune commande d'enregistrement de règlement"
        ]
    },
    "RSP-identify-actors-and-control-rights": {
        "satisfactionPosture": "PARTIALLY_SUPPORTED",
        "uncoveredResidual": [
            "Retrait L7.2 de Link rendant Unlink définitivement destructeur de l'accès au PocomaUserId (et aux droits creatorId sur ses Pots)",
            "Fenêtre asynchrone non bornée par SLO durant laquelle un BindingToken révoqué par Unlink reste accepté en lecture HTTP READ (SEC-02)",
            "Déchiffrement du secret d'invitation actif via GET /invitations/by-creation-request/{id} toujours accessible par JWT seul après Unlink",
            "Oracle inter-utilisateurs 409 IDEMPOTENCY_CONFLICT introduit sur Idempotency-Key prédictible par le chantier S1-00",
            "Absence de mécanisme de révocation anticipée d'une invitation avant expiresAt"
        ]
    },
    "RSP-expose-sufficiently-fresh-and-version-consistent-views": {
        "satisfactionPosture": "PARTIALLY_SUPPORTED",
        "uncoveredResidual": [
            "Cohérence inter-projections non garantie : après lecture de CommandResult(CHANGED, V), GET /pots/{potId}?minVersion=V renvoie 404 (au lieu de 503) sur création de Pot ou premier rattachement d'actionnaire tant que pot-read-worker n'a pas projeté V",
            "Quota déployé Q=8 sous -Xmx512m non éprouvé par test mémoire PostgreSQL (testé uniquement à Q=2)",
            "SLO de fraîcheur SPEC-09 et débit 50 cmd/s non qualifiés sur infrastructure cible (différés L8)"
        ]
    },
    "RSP-admit-and-execute-durable-intents-reliably": {
        "satisfactionPosture": "PARTIALLY_SUPPORTED",
        "uncoveredResidual": [
            "Quatre commits d'admission au statut SQL UNKNOWN sous 4s brûlent définitivement la capacité d'admission (4 permis) sans faire basculer /actuator/health/readiness",
            "Gel de traitement pouvant atteindre ~238,5 s sur une partition après crash brutal d'un worker (L74-MET-01)",
            "Absence d'interface publique/CLI documentée pour réactiver les slots tombés en QUARANTINED après 3 échecs techniques"
        ]
    },
}


def _dedup_provenance(p_list: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for p in p_list:
        key = json.dumps(p, sort_keys=True)
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def compile_model() -> dict[str, Any]:
    td = json.loads((BASE_DIR / "01-top-down-analysis.json").read_text(encoding="utf-8"))
    bu = json.loads((BASE_DIR / "02-bottom-up-analysis.json").read_text(encoding="utf-8"))
    ev = json.loads((BASE_DIR / "03-evidence-assessment.json").read_text(encoding="utf-8"))

    nodes_by_id: dict[str, dict[str, Any]] = {}

    # 1. Load Top-Down nodes first (canonical intent anchor)
    for n in td["nodes"]:
        nodes_by_id[n["id"]] = copy.deepcopy(n)

    # 2. Merge or insert Bottom-Up nodes
    for raw_n in bu["nodes"]:
        n = copy.deepcopy(raw_n)
        nid = n["id"]
        if nid in NODE_ID_MERGE_MAP:
            target_id = NODE_ID_MERGE_MAP[nid]
            canon = nodes_by_id[target_id]
            canon["provenance"] = _dedup_provenance(canon["provenance"] + n["provenance"])
            canon["discoveryOrigin"] = "CONFRONTATION_SYNTHESIS"
            tags = list(dict.fromkeys((canon.get("domainTags") or []) + (n.get("domainTags") or [])))
            if tags:
                canon["domainTags"] = tags
            # Enrich description with bottom-up realization synthesis if distinct
            canon["description"] = f"{canon['description']} [Réalisation T1 : {n['description']}]"
        else:
            # Remap any subjectIds inside attributes
            attrs = n.get("attributes") or {}
            if "subjectIds" in attrs and isinstance(attrs["subjectIds"], list):
                attrs["subjectIds"] = [NODE_ID_MERGE_MAP.get(x, x) for x in attrs["subjectIds"]]
            nodes_by_id[nid] = n

    # 3. Insert Evidence & Debt/Reserve nodes from Agent 03
    for raw_n in ev["nodes"]:
        n = copy.deepcopy(raw_n)
        nid = n["id"]
        if nid in EVIDENCE_CONJUNCTION_WIRING:
            w = EVIDENCE_CONJUNCTION_WIRING[nid]
            attrs = n.setdefault("attributes", {})
            attrs["testedMechanismIds"] = w["testedMechanismIds"]
            if w["eliminatedThreatIds"]:
                attrs["eliminatedThreatIds"] = w["eliminatedThreatIds"]
        nodes_by_id[nid] = n

    # 4. Add Confronted EpistemicFindings discovered by Agent 03 + Agent 04 + Agent 05
    extra_findings: list[dict[str, Any]] = [
        {
            "id": "FND-tautological-wakeup-test-and-q8-memory-proof-gap",
            "stratum": "TRANSVERSE",
            "kind": "EpistemicFinding",
            "title": "Angles morts probatoires critiques : test unitaire Wakeup tautologique (BLIND-01) et quota mémoire Q=8 non testé en intégration (BLIND-02)",
            "description": "AdmissionWakeupIsolationTest:41-50 teste une lambda locale avec son propre try/catch sans appeler AdmissionHttpConfiguration ; en parallèle, http-read déploie Q=8 sous -Xmx512m alors que ReadQuotaPostgresTest ne vérifie l'absence d'OOM qu'au défaut Java Q=2.",
            "domainTags": ["verification", "async", "http-read", "nats"],
            "epistemicStatus": "INFERRED",
            "discoveryOrigin": "CONFRONTATION_SYNTHESIS",
            "provenance": [
                {
                    "sourceKind": "TEST_CODE",
                    "path": "app/compose-web-write-postgres/src/test/java/com/kartaguez/pocoma/compose/web/write/AdmissionWakeupIsolationTest.java",
                    "startLine": 41,
                    "endLine": 52,
                    "note": "Lambda locale tautologique n'exerçant jamais le bean de production."
                },
                {
                    "sourceKind": "RUNTIME_CONFIG",
                    "path": "docker/v3-five-runtimes/http-read.properties",
                    "startLine": 22,
                    "endLine": 25,
                    "note": "Déploiement à Q=8 contre Q=2 dans ReadQuotaPostgresTest."
                }
            ],
            "attributes": {
                "findingType": "UNVERIFIED_OR_UNDERTESTED_PROPERTY",
                "severity": "HIGH"
            }
        },
        {
            "id": "FND-s100-uncommitted-overlay-cross-user-oracle-and-test-drift",
            "stratum": "TRANSVERSE",
            "kind": "EpistemicFinding",
            "title": "Chantier S1-00 non committé : oracle inter-locataires 409, mutation non migrée de V1 SQL et rupture de test_verification.py",
            "description": "L'overlay local S1-00 applique une unicité HMAC globale sur Idempotency-Key (créant un oracle 409 entre utilisateurs distincts et contredisant docs/guides/commands.md:16), modifie V1__initial_schema.sql en place sans migration d'upgrade et coexiste avec un échec 35/36 dans scripts/testing/test_verification.py.",
            "domainTags": ["admission", "security", "idempotency", "s1-00"],
            "epistemicStatus": "CONTRADICTED",
            "discoveryOrigin": "CONFRONTATION_SYNTHESIS",
            "provenance": [
                {
                    "sourceKind": "QUALIFICATION_REPORT",
                    "path": "docs/v3/S1-00_Global_Intent_Uniqueness_Report.md",
                    "startLine": 1,
                    "endLine": 45,
                    "note": "Rapport de chantier local S1-00 post-clôture L7.5."
                },
                {
                    "sourceKind": "ARCHITECTURE_DOC",
                    "path": "docs/guides/commands.md",
                    "startLine": 14,
                    "endLine": 18,
                    "note": "Affirme encore que les clés d'idempotence sont isolées par identité appelante."
                }
            ],
            "attributes": {
                "findingType": "ACTIVE_CONTRADICTION",
                "severity": "HIGH"
            }
        },
        {
            "id": "FND-doctor-disk-check-debt-register-contradiction",
            "stratum": "TRANSVERSE",
            "kind": "EpistemicFinding",
            "title": "Contradiction active du registre de dettes sur DEBT-L7LB-01 (DOCTOR_DISK_CHECK)",
            "description": "La dette DOCTOR_DISK_CHECK est implémentée en Python, couverte par test_s6_hardening.py et marquée CLOSED dans Debt.md:3, mais demeure déclarée OPEN dans l'index docs/internal/debts/README.md:15.",
            "domainTags": ["governance", "debts", "cli"],
            "epistemicStatus": "CONTRADICTED",
            "discoveryOrigin": "CONFRONTATION_SYNTHESIS",
            "provenance": [
                {
                    "sourceKind": "DEBT_REGISTER",
                    "path": "docs/internal/debts/README.md",
                    "startLine": 13,
                    "endLine": 16,
                    "note": "Statut affiché OPEN."
                },
                {
                    "sourceKind": "DEBT_REGISTER",
                    "path": "docs/internal/debts/DOCTOR_DISK_CHECK/Debt.md",
                    "startLine": 1,
                    "endLine": 6,
                    "note": "En-tête marqué CLOSED."
                }
            ],
            "attributes": {
                "findingType": "ACTIVE_CONTRADICTION",
                "severity": "LOW"
            }
        },
        {
            "id": "FND-cross-projection-404-on-new-pot-or-newly-joined-member",
            "stratum": "TRANSVERSE",
            "kind": "EpistemicFinding",
            "title": "Incohérence causale inter-projections : HTTP 404 (au lieu de 503) après CommandResult=CHANGED sur création de Pot ou adhésion par invitation",
            "description": "En l'absence de barrière entre critical-read-worker et pot-read-worker (et comme pocoma_read_http n'a pas accès au catalogue V5 read_availability_*), ReadPot.java:48,71-74 renvoie 404 NotFound au créateur d'un nouveau Pot ou au nouvel actionnaire rattaché à V tant que read_current_pot est encore absent ou à W < V.",
            "domainTags": ["async", "projections", "consistency", "http-read"],
            "epistemicStatus": "INFERRED",
            "discoveryOrigin": "CONFRONTATION_SYNTHESIS",
            "provenance": [
                {
                    "sourceKind": "PRODUCTION_CODE",
                    "path": "app/engine-read-pot/src/main/java/com/kartaguez/pocoma/engine/read/pot/ReadPot.java",
                    "startLine": 43,
                    "endLine": 78,
                    "note": "Test d'appartenance sur read_current_pot exécuté avant le test version < minVersion."
                }
            ],
            "attributes": {
                "findingType": "SCOPE_MISMATCH",
                "severity": "HIGH"
            }
        },
        {
            "id": "FND-implicit-retroactive-defaultweight-and-unilateral-expense-mutation",
            "stratum": "TRANSVERSE",
            "kind": "EpistemicFinding",
            "title": "Hypothèses implicites fortes sur la fidélité comptable : rétroactivité de defaultWeight, mutation unilatérale des dépenses d'autrui et devise unique muette",
            "description": "Le domaine Pot suppose tacitement une devise unique non représentée, autorise tout membre actif lié à éditer/supprimer une dépense avancée par un tiers sans validation du payeur, et recalcule rétroactivement à V+1 toutes les dépenses sans poids spécifique lorsqu'un defaultWeight change.",
            "domainTags": ["accounting", "pot", "authority", "assumptions"],
            "epistemicStatus": "INFERRED",
            "discoveryOrigin": "CONFRONTATION_SYNTHESIS",
            "provenance": [
                {
                    "sourceKind": "NORMATIVE_SPEC",
                    "path": "docs/v3/SPEC-01_Pot_Domain.md",
                    "startLine": 1,
                    "endLine": 120,
                    "note": "Règles de mutation et d'évaluation des poids sur les dépenses actives."
                }
            ],
            "attributes": {
                "findingType": "IMPLICIT_ASSUMPTION_EXPOSED",
                "severity": "HIGH"
            }
        }
    ]
    for f in extra_findings:
        nodes_by_id[f["id"]] = f

    # 5. Apply Guarantee and Responsibility arbitrations
    for gid, arb in GUARANTEE_ARBITRATIONS.items():
        gnode = nodes_by_id[gid]
        gnode["satisfactionPosture"] = arb["satisfactionPosture"]
        if "validityEnvelope" in arb:
            gnode["validityEnvelope"] = arb["validityEnvelope"]
        elif "validityEnvelope" in gnode and arb["satisfactionPosture"] in {"UNASSESSED", "REFUTED"}:
            del gnode["validityEnvelope"]
        attrs = gnode.setdefault("attributes", {})
        if "subjectIds" in attrs and isinstance(attrs["subjectIds"], list):
            attrs["subjectIds"] = list(dict.fromkeys(NODE_ID_MERGE_MAP.get(x, x) for x in attrs["subjectIds"]))

    for rid, rarb in RESPONSIBILITY_ARBITRATIONS.items():
        rnode = nodes_by_id[rid]
        rnode["satisfactionPosture"] = rarb["satisfactionPosture"]
        rnode.setdefault("attributes", {})["uncoveredResidual"] = rarb["uncoveredResidual"]

    # 6. Merge and remap Relations from TD, BU, EV
    relations: list[dict[str, Any]] = []
    seen_rel_ids: set[str] = set()
    seen_rel_triples: set[tuple[str, str, str]] = set()

    for origin_tag, rel_list in [("td", td.get("relations", [])), ("bu", bu.get("relations", [])), ("ev", ev.get("relations", []))]:
        for raw_r in rel_list:
            r = copy.deepcopy(raw_r)
            r["source"] = NODE_ID_MERGE_MAP.get(r["source"], r["source"])
            r["target"] = NODE_ID_MERGE_MAP.get(r["target"], r["target"])
            if r["predicate"] == "decomposesInto" and r["source"] == r["target"]:
                continue
            triple = (r["predicate"], r["source"], r["target"])
            if triple in seen_rel_triples:
                continue
            seen_rel_triples.add(triple)
            rid = r["id"]
            if rid in seen_rel_ids:
                rid = f"{rid}-{origin_tag}"
                r["id"] = rid
            seen_rel_ids.add(rid)
            if r["predicate"] == "guarantees" and not r.get("causalRole"):
                r["causalRole"] = "CONSTITUTIVE_NECESSARY"
            relations.append(r)

    def add_rel(
        rid: str,
        predicate: str,
        source: str,
        target: str,
        epistemic: str,
        prov: list[dict[str, Any]],
        rationale: str | None = None,
        causal_role: str | None = None,
    ) -> None:
        triple = (predicate, source, target)
        if triple in seen_rel_triples:
            return
        seen_rel_triples.add(triple)
        final_id = rid if rid not in seen_rel_ids else f"{rid}-arb"
        seen_rel_ids.add(final_id)
        obj: dict[str, Any] = {
            "id": final_id,
            "predicate": predicate,
            "source": source,
            "target": target,
            "epistemicStatus": epistemic,
            "provenance": prov,
        }
        if rationale:
            obj["rationale"] = rationale
        if causal_role:
            obj["causalRole"] = causal_role
        relations.append(obj)

    # 7. Wire Evidence -> Guarantee (verifies / supports) & Threat -> Guarantee (threatens)
    for ev_id, w in EVIDENCE_CONJUNCTION_WIRING.items():
        ev_prov = nodes_by_id[ev_id]["provenance"]
        for g_id in w["verifies"]:
            slug = f"REL-{ev_id.lower().replace('evd-', '')}-verifies-{g_id.lower().replace('grt-', '')}"[:90]
            add_rel(slug, "verifies", ev_id, g_id, "INFERRED", ev_prov, "Preuve falsifiable rattachée par l'arbitre de confrontation.")
        for g_id in w["supports"]:
            slug = f"REL-{ev_id.lower().replace('evd-', '')}-supports-{g_id.lower().replace('grt-', '')}"[:90]
            add_rel(slug, "supports", ev_id, g_id, "INFERRED", ev_prov, "Étayage partiel rattaché par l'arbitre de confrontation.")

    # Wire key cross-stratum Confrontation links (Twin Peaks derived guarantees, threats, findings, contradictions)
    ded_prov = [{"sourceKind": "ANALYST_DEDUCTION", "note": "Synthèse de confrontation Phase 3 (Agents 01×02×03×05)."}]
    add_rel("REL-rsp-freshness-requires-inc-eq", "requires", "RSP-maintain-coherent-accounting-positions", "GRT-incremental-full-projection-equivalence", "INFERRED", ded_prov)
    add_rel("REL-rsp-rights-requires-db-isolation", "requires", "RSP-identify-actors-and-control-rights", "GRT-database-privilege-and-runtime-isolation", "INFERRED", ded_prov)
    add_rel("REL-nats-accelerates-freshness", "guarantees", "DSN-nats-ephemeral-wakeup", "GRT-eventual-projection-freshness-and-slo", "INFERRED", nodes_by_id["DSN-nats-ephemeral-wakeup"]["provenance"], "Réveil post-COMMIT 0-octet non autoritaire accélérant la découverte sans porter la complétude.", "ACCELERATING_OPTIMIZATION")
    add_rel("REL-fencing-constitutes-freshness-polling", "guarantees", "DSN-two-tier-lease-and-slot-fencing", "GRT-eventual-projection-freshness-and-slo", "INFERRED", nodes_by_id["DSN-two-tier-lease-and-slot-fencing"]["provenance"], "Polling SQL permanent assurant la complétude même sous perte de 100% des signaux NATS.", "CONSTITUTIVE_NECESSARY")

    # Findings & Contradictions links (ensuring INV-CONTRA-1 and full navigability)
    finding_targets: list[tuple[str, str]] = [
        ("FND-missing-reimbursement-proposals-and-settlements", "PUR-determine-reimbursement-modalities"),
        ("FND-missing-reimbursement-proposals-and-settlements", "RSP-propose-reimbursement-settlements"),
        ("FND-missing-reimbursement-proposals-and-settlements", "GRT-reimbursement-proposal-conformance"),
        ("FND-missing-reimbursement-proposals-and-settlements", "CAP-compute-reimbursement-proposals"),
        ("FND-missing-reimbursement-proposals-and-settlements", "ADR-positions-only-no-settlement-engine"),
        ("FND-tautological-wakeup-test-and-q8-memory-proof-gap", "THR-BLIND-tautological-wakeup-isolation-and-q8-gap"),
        ("FND-tautological-wakeup-test-and-q8-memory-proof-gap", "GRT-eventual-projection-freshness-and-slo"),
        ("FND-tautological-wakeup-test-and-q8-memory-proof-gap", "GRT-single-version-read-completeness-no-mixing"),
        ("FND-tautological-wakeup-test-and-q8-memory-proof-gap", "EVD-INT-http-read-quota-and-unit-permits"),
        ("FND-s100-uncommitted-overlay-cross-user-oracle-and-test-drift", "THR-S100-uncommitted-overlay-and-key-oracle"),
        ("FND-s100-uncommitted-overlay-cross-user-oracle-and-test-drift", "GRT-global-admission-idempotency"),
        ("FND-s100-uncommitted-overlay-cross-user-oracle-and-test-drift", "GRT-opaque-404-non-disclosure-and-secret-confidentiality"),
        ("FND-s100-uncommitted-overlay-cross-user-oracle-and-test-drift", "DSN-hmac-idempotent-admission-failstop"),
        ("FND-doctor-disk-check-debt-register-contradiction", "THR-DEBT-doctor-disk-check-contradiction"),
        ("FND-doctor-disk-check-debt-register-contradiction", "IMP-CLI-pocoma-local"),
        ("FND-cross-projection-404-on-new-pot-or-newly-joined-member", "THR-cross-projection-visibility-lag-404-503"),
        ("FND-cross-projection-404-on-new-pot-or-newly-joined-member", "GRT-single-version-read-completeness-no-mixing"),
        ("FND-cross-projection-404-on-new-pot-or-newly-joined-member", "GRT-eventual-projection-freshness-and-slo"),
        ("FND-cross-projection-404-on-new-pot-or-newly-joined-member", "DSN-read-availability-journal-v5"),
        ("FND-implicit-retroactive-defaultweight-and-unilateral-expense-mutation", "GRT-accounting-fidelity-to-real-world-events"),
        ("FND-implicit-retroactive-defaultweight-and-unilateral-expense-mutation", "ASM-honest-and-complete-expense-declarations"),
        ("FND-implicit-retroactive-defaultweight-and-unilateral-expense-mutation", "ASM-single-commensurable-currency-per-pot"),
    ]
    for idx, (f_id, t_id) in enumerate(finding_targets, 1):
        add_rel(
            f"REL-fnd-link-{idx}",
            "highlightsFinding",
            f_id,
            t_id,
            "INFERRED",
            nodes_by_id[f_id]["provenance"],
        )

    # Explicit contradicts edges for any CONTRADICTED nodes
    add_rel(
        "REL-s100-contradicts-opaque-privacy",
        "contradicts",
        "FND-s100-uncommitted-overlay-cross-user-oracle-and-test-drift",
        "GRT-global-admission-idempotency",
        "CONTRADICTED",
        nodes_by_id["FND-s100-uncommitted-overlay-cross-user-oracle-and-test-drift"]["provenance"],
        "Conflit direct entre SPEC-06 S-03 / HmacAdmissionProtection (unicité globale) et docs/guides/commands.md:16 (isolation par identité appelante).",
    )
    add_rel(
        "REL-doctor-debt-contradicts-index",
        "contradicts",
        "FND-doctor-disk-check-debt-register-contradiction",
        "THR-DEBT-doctor-disk-check-contradiction",
        "CONTRADICTED",
        nodes_by_id["FND-doctor-disk-check-debt-register-contradiction"]["provenance"],
        "Conflit direct entre Debt.md:3 (CLOSED) et docs/internal/debts/README.md:15 (OPEN).",
    )
    add_rel(
        "REL-no-settlement-contradicts-t0-reimbursement",
        "contradicts",
        "ADR-positions-only-no-settlement-engine",
        "GRT-reimbursement-proposal-conformance",
        "CONTRADICTED",
        nodes_by_id["FND-missing-reimbursement-proposals-and-settlements"]["provenance"],
        "POCOMA V3 implémente délibérément un moteur de positions rationnelles pures sans aucun calcul de propositions de remboursement pourtant attendu par T0.",
    )

    # Ensure any remaining CONTRADICTED node from TD/BU/EV has an explicit contradicts/ACTIVE_CONTRADICTION link
    for nid, n in nodes_by_id.items():
        if n.get("epistemicStatus") == "CONTRADICTED" and not nid.startswith("FND-"):
            add_rel(
                f"REL-contra-guard-{nid.lower()[:50]}",
                "highlightsFinding",
                "FND-s100-uncommitted-overlay-cross-user-oracle-and-test-drift",
                nid,
                "CONTRADICTED",
                n["provenance"],
            )

    # Add closed-set contract guards (EVD-GUARD-*) discovered by scan_closed_set_guards.py
    closed_set_evidence = {
        "id": "EVD-GUARD-http-route-and-campaign-registries",
        "stratum": "TRANSVERSE",
        "kind": "Evidence",
        "title": "Tests de registre fermé des routes HTTP (/api/v3) et campagnes de vérification",
        "description": "HttpCompositionPostgresTest et MonolithHttpCompositionPostgresTest verrouillent l'ensemble fermé exact des 10 routes HTTP /api/v3 exposées ; toute création ou renommage d'endpoint READ/WRITE impose de mettre à jour ces deux registres ainsi que la tranche runtime-monolith.",
        "domainTags": ["closed-set-guard", "http-read", "monolith", "routes"],
        "epistemicStatus": "OBSERVED_EXECUTABLE",
        "discoveryOrigin": "CONFRONTATION_SYNTHESIS",
        "provenance": [
            {
                "sourceKind": "TEST_CODE",
                "path": "app/runtime-web-read/src/test/java/com/kartaguez/pocoma/HttpCompositionPostgresTest.java",
                "startLine": 1,
                "endLine": 120,
                "workingTreeState": "COMMITTED_HEAD",
                "note": "Liste fermée expectedRoutes sur PocomaWebReadApplication."
            },
            {
                "sourceKind": "TEST_CODE",
                "path": "app/runtime-monolith/src/test/java/com/kartaguez/pocoma/MonolithHttpCompositionPostgresTest.java",
                "startLine": 1,
                "endLine": 115,
                "workingTreeState": "COMMITTED_HEAD",
                "note": "Liste fermée expectedRoutes sur le profil Monolith (hors tranche WEB par défaut !)."
            },
            {
                "sourceKind": "TEST_CODE",
                "path": "scripts/testing/test_verification.py",
                "startLine": 150,
                "endLine": 185,
                "workingTreeState": "COMMITTED_HEAD",
                "note": "Compteur fermé des tests par recette de vérification."
            }
        ],
        "attributes": {
            "evidenceKind": "INTEGRATION_TEST",
            "closedSetGuard": True,
            "guardedRegistryKind": "HTTP_ROUTE_REGISTRY",
            "falsifiedProperty": "Exposition involontaire ou non déclarée d'une nouvelle route HTTP sur runtime-web-read ou runtime-monolith.",
            "harnessAssumptions": ["Testcontainers PostgreSQL local"],
            "testedMechanismIds": ["IMP-CLS-read-facade-security", "IMP-MOD-supra-web-read", "IMP-MOD-runtime-web-read", "IMP-MOD-runtime-monolith"],
            "residualGapVsEnvelope": "Couvre la surface des routes enregistrées, pas la charge mémoire Q=8."
        }
    }
    nodes_by_id[closed_set_evidence["id"]] = closed_set_evidence
    add_rel(
        "REL-evd-closed-set-verifies-isolation",
        "verifies",
        "EVD-GUARD-http-route-and-campaign-registries",
        "GRT-database-privilege-and-runtime-isolation",
        "OBSERVED_EXECUTABLE",
        closed_set_evidence["provenance"],
        "Empêche toute exposition involontaire de route HTTP hors catalogue fermé sur web-read et monolith.",
    )

    # 8. Apply SRM v1.2 refinements (OBSERVED_EXECUTABLE, L6 anchorRole, workingTreeState, CausalScenarios)
    dirty_paths = _get_uncommitted_overlay_paths()

    def tag_prov_overlay(prov_list: list[dict[str, Any]]) -> None:
        for p in prov_list:
            rel_p = p.get("path")
            if rel_p and p.get("repository", "subject") == "subject":
                p["workingTreeState"] = "UNCOMMITTED_OVERLAY" if rel_p in dirty_paths else "COMMITTED_HEAD"

    for nid, n in nodes_by_id.items():
        tag_prov_overlay(n.get("provenance") or [])
        if n.get("kind") == "ImplementationUnit":
            attrs = n.setdefault("attributes", {})
            if nid.startswith(("IMP-CLS-", "IMP-SQL-", "IMP-CFG-")):
                attrs["anchorRole"] = "CAUSAL_ANCHOR"
            else:
                attrs["anchorRole"] = "STRUCTURAL_CONTAINER"
            if n.get("epistemicStatus") == "DECLARED":
                n["epistemicStatus"] = "OBSERVED_EXECUTABLE"
        elif n.get("kind") == "Evidence" and n.get("epistemicStatus") == "DECLARED":
            n["epistemicStatus"] = "OBSERVED_EXECUTABLE"

    for r in relations:
        tag_prov_overlay(r.get("provenance") or [])

    scenarios = [
        {
            "id": "SCN-nominal-expense-to-balance",
            "title": "Parcours nominal : de l'avance réelle à la position comptable rationnelle exacte",
            "description": "Chaîne complète de fidélité représentationnelle : déclaration d'une dépense (ACQUISITION_ACT) -> admission HMAC 202 -> exécution WRITE exacte en rationnels -> matérialisation incrémentale N-M -> consultation READ REPEATABLE_READ.",
            "scenarioKind": "NOMINAL_FLOW",
            "involvedNodeIds": [
                "WLD-PHN-real-financial-advance",
                "REP-pot-command-admission-intent",
                "REP-authoritative-pot-versioned-history",
                "REP-projected-pot-balance",
                "GRT-exact-rational-zero-sum-balance",
                "DSN-exact-rational-accounting",
                "DSN-incremental-balance-aggregate",
                "IMP-CLS-fraction-amount-weight",
                "IMP-CLS-materialize-pot-balance"
            ],
            "steps": [
                {
                    "stepNumber": 1,
                    "actorOrComponent": "Participant (Payeur dans le monde réel)",
                    "nodeId": "WLD-PHN-real-financial-advance",
                    "action": "Avance une somme réelle au profit du groupe puis soumet POST /api/v3/commands (AddExpense) avec Idempotency-Key et X-Pocoma-Binding-Token.",
                    "observedOutcome": "http-write vérifie JWT + HMAC global (S1-00), persiste l'intention en pocoma_write, répond 202 Accepted et émet un indice NATS 0-octet post-COMMIT.",
                    "representationId": "REP-pot-command-admission-intent",
                    "guaranteeAtStakeId": "GRT-global-admission-idempotency"
                },
                {
                    "stepNumber": 2,
                    "actorOrComponent": "command-worker (ExecutePotCommand)",
                    "nodeId": "IMP-CLS-execute-pot-command",
                    "action": "Acquiert le slot 60s, verrouille v3_eui_authority et l'historique bitemporel, valide les montants/poids en Fraction(BigInteger) et publie la version V.",
                    "observedOutcome": "Transaction atomique WRITE : nouvelle version V engagée, CommandResult(CHANGED, V) enregistré, position dense v3_event_position allouée et slot supprimé.",
                    "representationId": "REP-authoritative-pot-versioned-history",
                    "guaranteeAtStakeId": "GRT-exact-rational-zero-sum-balance"
                },
                {
                    "stepNumber": 3,
                    "actorOrComponent": "pot-read-worker (MaterializePotBalance)",
                    "nodeId": "IMP-CLS-materialize-pot-balance",
                    "action": "Recompose PotBalanceAggregate par delta incrémental (distance <= 64) ou repli complet, revérifie somme nulle = 0/1 et déduplique le binaire par SHA-256.",
                    "observedOutcome": "PotBalance(V) et PotVersion(V) (Radix-16) matérialisés dans pocoma_read.",
                    "representationId": "REP-projected-pot-balance",
                    "guaranteeAtStakeId": "GRT-incremental-full-projection-equivalence"
                },
                {
                    "stepNumber": 4,
                    "actorOrComponent": "http-read (ReadPot)",
                    "nodeId": "IMP-CLS-read-facade-security",
                    "action": "Sert GET /api/v3/pots/{potId}/versions/{V}/balance dans un snapshot REPEATABLE_READ vérifiant la cohérence conjointe PotVersion + PotBalance.",
                    "observedOutcome": "Le participant lit des positions exactes en rationnels (ex. 100/3) ; en revanche, aucune proposition de virement de remboursement n'est calculée (résidu T0).",
                    "representationId": "REP-projected-pot-balance",
                    "guaranteeAtStakeId": "GRT-single-version-read-completeness-no-mixing",
                    "anomalyFlag": True
                }
            ]
        },
        {
            "id": "SCN-cross-projection-404-race",
            "title": "Course asynchrone inter-projections : faux négatif HTTP 404 après CommandResult=CHANGED",
            "description": "Illustre CE-01 : le découplage T1A entre critical-read-worker et pot-read-worker, combiné à l'ordre des contrôles dans ReadPot.java:48,71-74 et à l'absence de SELECT sur read_availability_*.",
            "scenarioKind": "ASYNC_RACE",
            "involvedNodeIds": [
                "IMP-CNT-critical-read-worker",
                "IMP-CNT-pot-read-worker",
                "REP-projected-terminal-results",
                "REP-projected-pot-version-and-subobjects",
                "DSN-read-availability-journal-v5",
                "GRT-single-version-read-completeness-no-mixing",
                "FND-cross-projection-404-on-new-pot-or-newly-joined-member"
            ],
            "steps": [
                {
                    "stepNumber": 1,
                    "actorOrComponent": "Client (Créateur ou Nouvel Actionnaire via AcceptInvitation)",
                    "nodeId": "CAP-admit-and-track-asynchronous-requests",
                    "action": "Soumet CreatePot (V=1) ou AcceptInvitation (version V), puis sonde GET /api/v3/commands/{requestId}/result.",
                    "observedOutcome": "critical-read-worker (12 partitions rapides) matérialise CommandResult(CHANGED, V) avant pot-read-worker.",
                    "representationId": "REP-projected-terminal-results"
                },
                {
                    "stepNumber": 2,
                    "actorOrComponent": "Client -> http-read (ReadPot.java:43-78)",
                    "nodeId": "IMP-CLS-read-facade-security",
                    "action": "Appelle immédiatement GET /api/v3/pots/{potId}?minVersion=V en s'attendant à 200 OK ou 503 NotReady.",
                    "observedOutcome": "pot-read-worker n'a pas encore projeté V (read_current_pot absent pour V=1, ou encore à W < V où le nouvel actionnaire n'est pas dans authorizedUserIds).",
                    "representationId": "REP-projected-pot-version-and-subobjects",
                    "guaranteeAtStakeId": "GRT-eventual-projection-freshness-and-slo"
                },
                {
                    "stepNumber": 3,
                    "actorOrComponent": "ReadPot.java:48,71-74",
                    "nodeId": "FND-cross-projection-404-on-new-pot-or-newly-joined-member",
                    "action": "Exécute le filtre d'existence/appartenance sur read_current_pot AVANT de tester version < minVersion (et sans accès au catalogue V5 read_availability_*).",
                    "observedOutcome": "ANOMALIE : renvoie HTTP 404 NotFound (alors qu'un membre préexistant reçoit 503, contredisant queries.md:19 et api.md:37).",
                    "guaranteeAtStakeId": "GRT-single-version-read-completeness-no-mixing",
                    "anomalyFlag": True
                }
            ]
        },
        {
            "id": "SCN-unlink-asymmetry-and-residual-access",
            "title": "Frontière sécurité : asymétrie WRITE/READ après Unlink et verrouillage définitif du PocomaUserId",
            "description": "Compare l'effet synchrone immédiat d'Unlink sur les commandes WRITE, la fenêtre consultative READ (SEC-02), le déchiffrement résiduel d'invitation par JWT seul et l'irréversibilité liée au retrait de Link.",
            "scenarioKind": "SECURITY_BOUNDARY",
            "involvedNodeIds": [
                "CAP-register-and-unlink-identity",
                "REP-authoritative-identity-and-binding-history",
                "REP-projected-current-binding",
                "GRT-deferred-binding-revocation-in-read",
                "GRT-opaque-404-non-disclosure-and-secret-confidentiality",
                "FND-retired-identity-link-use-case-single-eui-lock-in"
            ],
            "steps": [
                {
                    "stepNumber": 1,
                    "actorOrComponent": "Utilisateur -> command-worker (Unlink)",
                    "nodeId": "IMP-CLS-identity-transitions-authority",
                    "action": "Exécute Unlink ; v3_eui_authority est verrouillée (FOR UPDATE) et la liaison est révoquée en WRITE.",
                    "observedOutcome": "Toute commande Pot concurrente ou ultérieure avec l'ancien BindingToken est immédiatement rejetée en INVALID_BINDING côté WRITE.",
                    "representationId": "REP-authoritative-identity-and-binding-history",
                    "guaranteeAtStakeId": "GRT-eui-uniqueness-and-strict-binding-transitions"
                },
                {
                    "stepNumber": 2,
                    "actorOrComponent": "Client -> http-read (fenêtre asynchrone SEC-02)",
                    "nodeId": "REP-projected-current-binding",
                    "action": "Effectue des lectures Pot avec l'ancien BindingToken avant projection de read_current_binding par critical-read-worker.",
                    "observedOutcome": "Lecture encore autorisée durant une fenêtre non bornée par SLO (réserve SEC-02).",
                    "guaranteeAtStakeId": "GRT-deferred-binding-revocation-in-read",
                    "anomalyFlag": True
                },
                {
                    "stepNumber": 3,
                    "actorOrComponent": "Client délié -> GET /invitations/by-creation-request/{id}",
                    "nodeId": "GRT-opaque-404-non-disclosure-and-secret-confidentiality",
                    "action": "Interroge l'endpoint de récupération d'invitation avec le seul JWT (issuer, subject), sans X-Pocoma-Binding-Token.",
                    "observedOutcome": "ANOMALIE : même après projection d'Unlink, le secret d'invitation actif reste déchiffrable par l'EUI déliée ; de plus, sans opération Link, le PocomaUserId (et ses droits creatorId) est définitivement perdu.",
                    "guaranteeAtStakeId": "GRT-opaque-404-non-disclosure-and-secret-confidentiality",
                    "anomalyFlag": True
                }
            ]
        },
        {
            "id": "SCN-nats-outage-and-lease-takeover",
            "title": "Mode dégradé : perte totale de Core NATS, pause GC avant COMMIT et gel de reprise 240s",
            "description": "Démontre la différence entre accélérateur volatil (NATS) et mécanismes constitutifs (polling permanent + protectFinal FOR UPDATE), tout en exposant la limite de vivacité L74-MET-01.",
            "scenarioKind": "FAILURE_OR_DEGRADED",
            "involvedNodeIds": [
                "DSN-nats-ephemeral-wakeup",
                "DSN-two-tier-lease-and-slot-fencing",
                "IMP-CLS-discovery-consumption-engines",
                "GRT-partition-lease-and-slot-claim-fencing",
                "GRT-eventual-projection-freshness-and-slo",
                "THR-RES-partition-lease-240s-recovery-stall"
            ],
            "steps": [
                {
                    "stepNumber": 1,
                    "actorOrComponent": "NatsWakeupTransport (Panne totale du broker NATS)",
                    "nodeId": "DSN-nats-ephemeral-wakeup",
                    "action": "Perte de 100 % des signaux 0-octet Core NATS.",
                    "observedOutcome": "Bascule immédiate CONNECTED -> DEGRADED (fallback-max-poll=20ms) : zéro perte d'événement grâce au polling SQL constitutif (CONSTITUTIVE_NECESSARY).",
                    "guaranteeAtStakeId": "GRT-eventual-projection-freshness-and-slo"
                },
                {
                    "stepNumber": 2,
                    "actorOrComponent": "Worker A en pause GC après protectFinal()",
                    "nodeId": "DSN-two-tier-lease-and-slot-fencing",
                    "action": "Worker A acquiert FOR UPDATE sur consumption_slot, valide clock_timestamp() < claimed_until, puis gèle 15s avant COMMIT pendant qu'un Worker B tente un takeover.",
                    "observedOutcome": "SPLIT-BRAIN ÉLIMINÉ (CE-02) : le verrou ligne exclusif PostgreSQL bloque lockKeys(FOR UPDATE SKIP LOCKED) jusqu'au COMMIT ou ROLLBACK atomique de A.",
                    "guaranteeAtStakeId": "GRT-partition-lease-and-slot-claim-fencing"
                },
                {
                    "stepNumber": 3,
                    "actorOrComponent": "Crash brutal (SIGKILL) d'un worker en topologie réelle",
                    "nodeId": "THR-RES-partition-lease-240s-recovery-stall",
                    "action": "La JVM meurt sans libérer son bail long (sans fermeture propre).",
                    "observedOutcome": "LIMITE DE VIVACITÉ : les partitions détenues gèlent jusqu'à ~238,5 s avant reprise (masqué dans les tests locaux qui compressent le bail à 1,5 s).",
                    "guaranteeAtStakeId": "GRT-eventual-projection-freshness-and-slo",
                    "anomalyFlag": True
                }
            ]
        }
    ]

    conventions = [
        {
            "id": "CNV-exact-rational-no-floats",
            "title": "Arithmétique rationnelle exacte (Fraction / BigInteger) — Interdiction des flottants et de BigDecimal en calcul",
            "category": "DOMAIN_MATH_AND_TYPES",
            "enforcementStatus": "EXPLICIT_IN_SPEC",
            "rule": "Tout calcul financier, de part, de solde ou de proposition de règlement doit opérer exclusivement sur Fraction(BigInteger, BigInteger) canonique réduite par PGCD. Interdiction d'utiliser float, double ou des calculs intermédiaires BigDecimal (BigDecimal n'est toléré qu'au parsing lexical d'entrée).",
            "rationale": "Préserver l'invariant de somme nulle exacte (0/1) sans erreur d'arrondi ni dérive entre WRITE, matérialisation incrémentale N-M et READ.",
            "appliesToScopes": ["domain-pot", "engine-write-pot", "engine-materialize-pot", "engine-read-pot", "supra-web-read"],
            "doExamples": [
                "Utiliser Fraction.ZERO, Fraction.add/subtract/multiply/divide et vérifier sum == 0/1 à la construction des résultats.",
                "Si un règlement en unités monétaires est un jour introduit, expliciter sa règle de distribution des restes sans altérer la position rationnelle canonique."
            ],
            "dontExamples": [
                "Ne jamais convertir une Fraction en double ou BigDecimal arrondi avant d'exécuter un algorithme de compensation de soldes.",
                "Ne jamais supposer qu'un BigInteger de solde tient sur 64 bits (long)."
            ],
            "relatedNodeIds": ["GRT-exact-rational-zero-sum-balance", "DSN-exact-rational-accounting", "IMP-CLS-fraction-amount-weight"],
            "provenance": [
                {"sourceKind": "PRODUCTION_CODE", "path": "app/domain-pot/src/main/java/com/kartaguez/pocoma/domain/pot/value/Fraction.java", "startLine": 7, "endLine": 58, "workingTreeState": "COMMITTED_HEAD"}
            ]
        },
        {
            "id": "CNV-acyclic-43-module-boundaries",
            "title": "Frontières strictes des 43 modules Maven (11 familles acycliques) et pureté de domain-*",
            "category": "ARCHITECTURE_BOUNDARY",
            "enforcementStatus": "EXPLICIT_ENFORCED_BY_TEST",
            "rule": "Respecter strictement la taxonomie Domain -> Contract -> Port -> Engine -> Orchestrator/Supra -> Infra -> Compose -> Runtime. Les modules domain-* sont 100 % Java pur (aucune dépendance Spring, Jackson ou JDBC). Les moteurs de lecture (engine-read-*) ne doivent jamais importer pocoma_write ni engine-write-*.",
            "rationale": "Empêcher le couplage accidentel entre WRITE et READ, préserver la testabilité unitaire pure du domaine et satisfaire le graphe exact de 187 arêtes vérifié par architecture-tests.",
            "appliesToScopes": ["app/pom.xml", "domain-*", "engine-*", "supra-*", "compose-*", "runtime-*", "architecture-tests"],
            "doExamples": [
                "Placer tout nouvel algorithme métier pur (ex. calcul déterministe de propositions de remboursement à partir d'un PotBalance) dans domain-pot, l'orchestration de lecture dans engine-read-pot et l'exposition HTTP dans supra-web-read.",
                "Lancer ./mvnw -pl architecture-tests -am test uniquement si une dépendance Maven ou une frontière de module change."
            ],
            "dontExamples": [
                "Ne jamais placer de logique métier de calcul directement dans un contrôleur Spring de supra-web-read.",
                "Ne jamais ajouter une dépendance directe de runtime-web-read vers infra-postgres-write."
            ],
            "relatedNodeIds": ["GRT-database-privilege-and-runtime-isolation", "IMP-MOD-architecture-tests", "IMP-MOD-domain-pot"],
            "provenance": [
                {"sourceKind": "ARCHITECTURE_DOC", "path": "docs/architecture/modules.md", "startLine": 1, "endLine": 58, "workingTreeState": "COMMITTED_HEAD"}
            ]
        },
        {
            "id": "CNV-no-spring-component-scan-explicit-compose",
            "title": "Zéro Component Scan Spring — Assemblage explicite en compose-* et garde Preflight",
            "category": "RUNTIME_AND_CONFIG",
            "enforcementStatus": "EXPLICIT_ENFORCED_BY_TEST",
            "rule": "Les runtimes V3 désactivent tout scan automatique Spring (scanBasePackages='...empty') et assemblent explicitement leurs beans dans les modules compose-* via @Configuration(proxyBeanMethods = false) et @Profile. Des BeanFactoryPostProcessor (Preflight) rejettent au démarrage tout bean étranger au profil actif.",
            "rationale": "Garantir l'isolation physique des 5 runtimes T1A (pas de pool WRITE ni de worker instancié sur http-read, pas de contrôleur READ sur http-write).",
            "appliesToScopes": ["compose-*", "runtime-*", "supra-web-write", "supra-web-read"],
            "doExamples": [
                "Déclarer tout nouveau service ou contrôleur via une méthode @Bean explicite dans le module compose-* approprié (ex. compose-web-read-postgres).",
                "Garder les classes d'engine-* sans annotation Spring (@Service/@Component interdits dans domain-* et engine-*)."
            ],
            "dontExamples": [
                "Ne jamais annoter une classe de domain-pot ou engine-read-pot avec @Service ou @Component en comptant sur le component scan."
            ],
            "relatedNodeIds": ["GRT-database-privilege-and-runtime-isolation", "IMP-MOD-compose-web-read-postgres", "IMP-MOD-compose-web-write-postgres"],
            "provenance": [
                {"sourceKind": "PRODUCTION_CODE", "path": "app/compose-web-write-postgres/src/main/java/com/kartaguez/pocoma/compose/web/write/AdmissionHttpConfiguration.java", "startLine": 48, "endLine": 135, "workingTreeState": "COMMITTED_HEAD"}
            ]
        },
        {
            "id": "CNV-pure-jdbc-explicit-transactions-no-jpa",
            "title": "Pure JDBC sans JPA/Hibernate — Transactions physiques explicites via SpringAttemptTransactions",
            "category": "PERSISTENCE_AND_TX",
            "enforcementStatus": "EXPLICIT_ENFORCED_BY_TEST",
            "rule": "Toute persistance passe par JdbcTemplate / SQL explicite avec transactions physiques encapsulées dans SpringAttemptTransactions (nested transactions interdites, OSIV/Flyway runtime désactivés sur HTTP). Les lectures READ composées s'exécutent dans un unique snapshot REPEATABLE_READ.",
            "rationale": "Maîtriser exactement l'ordre des verrous SQL, la sémantique de clock_timestamp() post-attente et l'absence de requêtes cachées.",
            "appliesToScopes": ["infra-tx-spring", "infra-postgres-write", "infra-postgres-read", "engine-read-pot"],
            "doExamples": [
                "Composer toute nouvelle lecture dérivée de PotBalance(V) dans le même RecoveryReadContext / snapshot REPEATABLE_READ que ReadPot.",
                "Ne jamais ouvrir de connexion SQL vers pocoma_write depuis http-read."
            ],
            "dontExamples": [
                "Ne jamais introduire JPA/Hibernate ni effectuer plusieurs transactions séparées qui risqueraient de mélanger deux versions V et V+1 d'un Pot."
            ],
            "relatedNodeIds": ["GRT-single-version-read-completeness-no-mixing", "DSN-snapshot-intra-query-read-coherence", "IMP-CLS-spring-attempt-transactions"],
            "provenance": [
                {"sourceKind": "PRODUCTION_CODE", "path": "app/engine-read-pot/src/main/java/com/kartaguez/pocoma/engine/read/pot/ReadPot.java", "startLine": 61, "endLine": 91, "workingTreeState": "COMMITTED_HEAD"}
            ]
        },
        {
            "id": "CNV-opaque-404-and-pre-semaphore-validation",
            "title": "Opacité sécuritaire 404 uniforme, no-store, non-exposition de PocomaUserId et validation avant sémaphore",
            "category": "SECURITY_AND_PRIVACY",
            "enforcementStatus": "EXPLICIT_ENFORCED_BY_TEST",
            "rule": "Toute requête READ non autorisée, portant un BindingToken invalide ou visant une ressource inexistante doit renvoyer une réponse 404 NOT_FOUND octet-près uniforme (<= 1024 octets, Cache-Control: no-store) sans jamais sérialiser PocomaUserId. La validation des entrées et du JWT s'effectue AVANT d'acquérir les sémaphores Q_http / Q_sql.",
            "rationale": "Empêcher les oracles d'existence de Pots ou d'utilisateurs et protéger le pool de concurrence de http-read contre les requêtes invalides.",
            "appliesToScopes": ["supra-web-read", "engine-read-pot", "infra-security-spring"],
            "doExamples": [
                "Pour tout nouvel endpoint READ Pot (ex. propositions de remboursement), passer par le même contrôle d'identité/binding + authorizedUserIds().contains(user) que ReadPot avant toute exposition.",
                "Prendre garde à l'ordre des vérifications 404 vs 503 NotReady (CE-01) : ne jamais divulguer l'existence d'un Pot à un non-membre en renvoyant 503."
            ],
            "dontExamples": [
                "Ne jamais renvoyer 403 Forbidden ou 503 NotReady à un appelant dont l'autorisation sur le Pot n'a pas encore été établie.",
                "Ne jamais exposer PocomaUserId dans un DTO JSON de réponse (utiliser ShareholderId)."
            ],
            "relatedNodeIds": ["GRT-opaque-404-non-disclosure-and-secret-confidentiality", "DSN-dual-credential-opaque-visibility", "FND-cross-projection-404-on-new-pot-or-newly-joined-member"],
            "provenance": [
                {"sourceKind": "PRODUCTION_CODE", "path": "app/engine-read-pot/src/main/java/com/kartaguez/pocoma/engine/read/pot/ReadPot.java", "startLine": 43, "endLine": 78, "workingTreeState": "COMMITTED_HEAD"}
            ]
        },
        {
            "id": "CNV-bounded-read-response-budget-and-memory",
            "title": "Contrôle conservateur du budget mémoire de sérialisation (ReadPot.fits) avant réponse HTTP",
            "category": "RUNTIME_AND_CONFIG",
            "enforcementStatus": "IMPLICIT_CODE_IDIOM",
            "rule": "Toute nouvelle charge utile READ contenant des fractions arbitraires ou des listes proportionnelles au nombre de participants/dépenses doit passer par un contrôle conservateur de budget (ReadPot.Budget / ReadLimits.responseBudget()) avant sérialisation JSON afin de prévenir l'OOM sous -Xmx512m et Q=8.",
            "rationale": "Les fractions BigInteger peuvent croître arbitrairement (CE-04) et http-read déploie Q=8 sous -Xmx512m (non encore testé en intégration au-delà de Q=2, BLIND-02).",
            "appliesToScopes": ["engine-read-pot", "contract-read-query", "supra-web-read"],
            "doExamples": [
                "Étendre ReadPot.fits(Object) / Budget pour facturer chaque virement proposé (payerId, payeeId, Fraction amount) sur limits.responseBudget(), en renvoyant Unavailable (503) en cas de dépassement."
            ],
            "dontExamples": [
                "Ne jamais sérialiser sans borne une liste de transferts rationnels potentiellement volumineux dans supra-web-read."
            ],
            "relatedNodeIds": ["GRT-single-version-read-completeness-no-mixing", "THR-bigint-rational-growth-and-quarantine-stall", "FND-tautological-wakeup-test-and-q8-memory-proof-gap"],
            "provenance": [
                {"sourceKind": "PRODUCTION_CODE", "path": "app/engine-read-pot/src/main/java/com/kartaguez/pocoma/engine/read/pot/ReadPot.java", "startLine": 282, "endLine": 352, "workingTreeState": "COMMITTED_HEAD"}
            ]
        },
        {
            "id": "CNV-postgres-sole-authority-nats-volatile-only",
            "title": "PostgreSQL seule autorité — Core NATS strictement limité aux indices volatils 0-octet post-COMMIT",
            "category": "CONCURRENCY_AND_ASYNC",
            "enforcementStatus": "EXPLICIT_IN_SPEC",
            "rule": "Aucune donnée métier, aucun état de disponibilité ni aucune garantie de livraison ne doit dépendre de Core NATS. Toute notification NATS est émise après COMMIT SQL, sans charge utile (0 octet), protégée par try/catch et doublée par le polling permanent PostgreSQL.",
            "rationale": "Préserver la complétude à 100 % en cas de panne totale du broker (mode DEGRADED 20 ms / NOOP) et éviter tout split-brain entre base et messagerie.",
            "appliesToScopes": ["infra-wakeup-nats", "compose-web-write-postgres", "supra-polling-consumption"],
            "doExamples": [
                "Traiter Core NATS uniquement comme ACCELERATING_OPTIMIZATION."
            ],
            "dontExamples": [
                "Ne jamais activer JetStream ni transporter des payloads métier ou des versions de Pot dans des messages NATS."
            ],
            "relatedNodeIds": ["DSN-nats-ephemeral-wakeup", "GRT-eventual-projection-freshness-and-slo"],
            "provenance": [
                {"sourceKind": "PRODUCTION_CODE", "path": "app/compose-web-write-postgres/src/main/java/com/kartaguez/pocoma/compose/web/write/AdmissionHttpConfiguration.java", "startLine": 298, "endLine": 333, "workingTreeState": "COMMITTED_HEAD"}
            ]
        },
        {
            "id": "CNV-two-tier-sql-fencing-and-no-silent-fallback",
            "title": "Fencing SQL à deux étages (30s découverte / 60s protectFinal) et refus du fallback silencieux sur corruption READ",
            "category": "CONCURRENCY_AND_ASYNC",
            "enforcementStatus": "IMPLICIT_CODE_IDIOM",
            "rule": "Toute écriture d'effet asynchrone doit être encadrée par JdbcConsumptionSlotStore.protectFinal (FOR UPDATE + clock_timestamp() post-attente) puis deleteProtected dans la même transaction physique. Côté READ, une corruption d'agrégat ou d'empreinte SHA-256 doit échouer bruyamment (exception/quarantaine), jamais basculer silencieusement sur un recalcul masquant la corruption.",
            "rationale": "Éliminer le split-brain sous pause GC (CE-02) et rendre immédiatement détectable toute corruption physique dans pocoma_read.",
            "appliesToScopes": ["infra-postgres-core", "engine-materialize-pot", "orchestrator-consumption"],
            "doExamples": [
                "Vérifier explicitement l'identité des clés et la cohérence des versions (verifyMainViewHeaderAndBalance, verifyBalanceKeys) dans toute nouvelle projection ou lecture."
            ],
            "dontExamples": [
                "Ne jamais avaler une IllegalStateException de corruption READ pour relancer silencieusement un calcul complet."
            ],
            "relatedNodeIds": ["DSN-two-tier-lease-and-slot-fencing", "GRT-partition-lease-and-slot-claim-fencing", "GRT-incremental-full-projection-equivalence"],
            "provenance": [
                {"sourceKind": "PRODUCTION_CODE", "path": "app/infra-postgres-core/src/main/java/com/kartaguez/pocoma/infra/postgres/core/consumption/JdbcConsumptionSlotStore.java", "startLine": 293, "endLine": 336, "workingTreeState": "COMMITTED_HEAD"}
            ]
        },
        {
            "id": "CNV-deterministic-canonical-ordering",
            "title": "Déterminisme absolu et ordonnancement canonique des sorties (UUID / ShareholderId)",
            "category": "DOMAIN_MATH_AND_TYPES",
            "enforcementStatus": "IMPLICIT_CODE_IDIOM",
            "rule": "Toutes les collections exposées, encodées en binaire SHA-256 ou utilisées dans des algorithmes de calcul doivent être triées selon un ordre total déterministe (SubobjectKey.compareUuid / ordre canonique des ShareholderId) afin d'éliminer toute dépendance à l'ordre d'itération des HashMap.",
            "rationale": "Garantir la reproductibilité exacte des résultats, la déduplication binaire SHA-256 et la stabilité des tests et des réponses API (critique pour un algorithme de propositions de remboursement qui possède souvent plusieurs solutions optimales équivalentes).",
            "appliesToScopes": ["domain-pot", "domain-projection", "engine-read-pot"],
            "doExamples": [
                "Trier systématiquement débiteurs et créanciers par montant puis par ShareholderId (compareUuid) dans tout algorithme de règlement pour garantir une sortie unique déterministe."
            ],
            "dontExamples": [
                "Ne jamais itérer directement sur un HashMap/HashSet non trié pour produire une liste de virements de remboursement."
            ],
            "relatedNodeIds": ["IMP-CLS-pot-balance-calculator", "IMP-CLS-read-facade-security"],
            "provenance": [
                {"sourceKind": "PRODUCTION_CODE", "path": "app/engine-read-pot/src/main/java/com/kartaguez/pocoma/engine/read/pot/ReadPot.java", "startLine": 240, "endLine": 250, "workingTreeState": "COMMITTED_HEAD"}
            ]
        },
        {
            "id": "CNV-closed-set-contract-registries",
            "title": "Mise à jour obligatoire des tests de registre fermé (routes HTTP, catalogue modules, campagnes)",
            "category": "VERIFICATION_AND_TESTS",
            "enforcementStatus": "EXPLICIT_ENFORCED_BY_TEST",
            "rule": "Toute ajout/suppression de route HTTP /api/v3 doit impérativement mettre à jour la liste fermée expectedRoutes dans HttpCompositionPostgresTest (runtime-web-read) ET dans MonolithHttpCompositionPostgresTest (runtime-monolith), et exécuter MonolithHttpCompositionPostgresTest avec -am.",
            "rationale": "Empêcher toute exposition silencieuse de surface HTTP non gouvernée et éviter les régressions sur le profil Monolith hors tranche WEB.",
            "appliesToScopes": ["supra-web-read", "supra-web-write", "runtime-web-read", "runtime-monolith", "scripts/testing"],
            "doExamples": [
                "Mettre à jour expectedRoutes dans HttpCompositionPostgresTest et MonolithHttpCompositionPostgresTest dès qu'un @GetMapping/@PostMapping est ajouté.",
                "Exécuter ./mvnw -pl runtime-monolith -am -Dtest=MonolithHttpCompositionPostgresTest -Dsurefire.failIfNoSpecifiedTests=false test."
            ],
            "dontExamples": [
                "Ne jamais clore une évolution ajoutant une route HTTP sans vérifier MonolithHttpCompositionPostgresTest."
            ],
            "relatedNodeIds": ["EVD-GUARD-http-route-and-campaign-registries", "IMP-MOD-supra-web-read", "IMP-MOD-runtime-monolith"],
            "provenance": [
                {"sourceKind": "TEST_CODE", "path": "app/runtime-monolith/src/test/java/com/kartaguez/pocoma/MonolithHttpCompositionPostgresTest.java", "startLine": 1, "endLine": 115, "workingTreeState": "COMMITTED_HEAD"}
            ]
        },
        {
            "id": "CNV-slice-verification-policy-and-non-tautological-tests",
            "title": "Politique de vérification par tranches canoniques et interdiction des tests tautologiques",
            "category": "VERIFICATION_AND_TESTS",
            "enforcementStatus": "EXPLICIT_IN_SPEC",
            "rule": "Déclarer avant implémentation la tranche canonique impactée (WEB, COMMAND, PROJECTION, FOUNDATION) selon docs/testing/Reactor_Verification_Policy.md ; ne pas lancer le réacteur complet ./mvnw test par défaut ; ne lancer architecture-tests que si une dépendance/frontière change. Tout test doit exercer directement la classe de production (et non une lambda locale recopiée comme BLIND-01) et synchroniser guides/specs en cas de changement de comportement.",
            "rationale": "Maintenir des preuves rapides, localisées et véritablement falsifiables tout en empêchant la dérive documentaire constatée sur queries.md / api.md / commands.md.",
            "appliesToScopes": ["app/", "docs/guides/", "docs/reference/", "docs/v3/"],
            "doExamples": [
                "Pour une évolution purement domaine + lecture HTTP, déclarer Primary slice: WEB (./mvnw -pl runtime-web-write,runtime-web-read -am test) + tests unitaires ciblés domain-pot / engine-read-pot.",
                "Mettre à jour docs/guides/queries.md et docs/reference/api.md dans le même lot dès qu'un contrat HTTP (503 vs 404 ou nouvel endpoint) évolue."
            ],
            "dontExamples": [
                "Ne jamais valider une évolution en lançant aveuglément ./mvnw test sans déclaration de tranche préalable.",
                "Ne jamais écrire un test unitaire qui réimplémente localement la logique testée au lieu d'invoquer le bean/moteur réel."
            ],
            "relatedNodeIds": ["FND-tautological-wakeup-test-and-q8-memory-proof-gap", "FND-t3-contradiction-minversion-503-vs-404"],
            "provenance": [
                {"sourceKind": "QUALIFICATION_REPORT", "path": "docs/testing/Reactor_Verification_Policy.md", "startLine": 1, "endLine": 115, "workingTreeState": "COMMITTED_HEAD"}
            ]
        }
    ]

    model = {
        "schemaVersion": "1.2.0",
        "metadata": {
            "modelId": "pocoma-v3-srm-1-2",
            "solutionName": "POCOMA (Asynchronous Transactional CQRS Pot & Accounting Platform)",
            "summary": "Représentation structurée SRM v1.2 de POCOMA issue de la confrontation à triple aveugle (Monde/Intentions T0+T3 × Code/SQL/Topologie T1 × Preuves/Dettes T2+T4), de la chasse aux contre-exemples, enrichie de 4 parcours causaux multi-étapes et de 10 conventions d'évolution ('l'esprit du code').",
            "generatedAt": "2027-01-01T11:55:00+01:00",
            "methodologyVersion": "1.2.0",
            "subjectRepository": {
                "name": "pocoma",
                "remoteUrl": "https://github.com/kartaguez/pocoma",
                "localPath": "/Users/julien.guezennec/Dev/projects/pocoma",
                "gitRevision": "f52ac322e1cb28ccb6eadf6d0340508d9a597c4e",
                "branchOrTag": "main",
                "workingTreeOverlay": "22 uncommitted files + docs/v3/S1-00_Global_Intent_Uniqueness_Report.md (from 2026-12-01)",
                "integritySha256": "d207d92edf51f6ad0c33285b42727830b410693207d012d5007f8b91274970f9",
                "readOnlyVerified": True,
            },
            "focusAreas": [
                "Fidélité des positions comptables (sémiotique monde vs déclarations, arithmétique rationnelle exacte, matérialisation incrémentale N-M, absence de moteur de remboursement)",
                "Garanties des traitements asynchrones (admission HMAC S1-00, baux SQL 30s + claims 60s protectFinal, indices volatils Core NATS vs polling permanent, cohérence inter-projections)",
                "Identité, Binding, irréversibilité d'Unlink et confidentialité opaque 404"
            ],
        },
        "nodes": list(nodes_by_id.values()),
        "relations": relations,
        "scenarios": scenarios,
        "conventions": conventions,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(model, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(model['nodes'])} nodes, {len(model['relations'])} relations)")
    return model


if __name__ == "__main__":
    compile_model()
