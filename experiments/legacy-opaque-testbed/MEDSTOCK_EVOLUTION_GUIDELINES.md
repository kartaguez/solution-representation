# Guidelines d'Évolution et Conventions d'Ingénierie — MedStock Service (Legacy)

> Généré automatiquement depuis le modèle SRM `medstock-legacy-srm-v1.2` (`schemaVersion: 1.2.0`, Git `d1bc0a131b`).
> Ce document explicite les choix structurants et les conventions explicites ou implicites (« l'esprit du code ») que toute évolution doit respecter afin d'éviter la dette architecturale et les régressions silencieuses.

## Décisions Structurantes d'Architecture (ADR) à ne pas contredire

- **`ADR-legacy-grace-period-hotfix` — Hotfix 2023-11 : tolérance de 24h (GRACE_SEC = 86400) sur l'expiration** : Ajout d'une constante GRACE_SEC = 86400 pour maintenir le service hospitalier en fonctionnement la nuit malgré des lots expirés, en contradiction directe avec la garantie README de rejet strict.
  - *Compromis assumé* : Disponibilité nocturne du service obtenue au prix de la violation silencieuse de la sûreté réglementaire (allocation de lots périmés jusqu'à 24h) et d'une divergence avec get_stock.
- **`ADR-override-expiry-role-bypass-hotfix` — Hotfix de contournement du contrôle de rôle sur override_expiry** : Conservation du paramètre `role` uniquement pour compatibilité de signature dans MedStockApi.override_expiry tout en supprimant le contrôle `role == 'PHARMACIST'`.
  - *Compromis assumé* : Évite des échecs d'appelants non-PHARMACIST au prix d'une faille critique d'escalade de privilèges permettant à n'importe qui de réactiver un lot expiré.

## 1. Frontières d'Architecture et Dépendances Modulaires

### `CNV-closed-route-registry` — Surface de routes verrouillée par test de registre fermé (api.ROUTES)
- **Statut** : `EXPLICITE — Gardé par test automatisé`
- **Périmètres concernés** : `src/api.py`, `tests/test_routes_registry.py`
- **Règle impérative** : La constante src.api.ROUTES doit contenir exactement {'/stock', '/reserve', '/dispense', '/override-expiry'} ; toute évolution de la surface exposée (ex. exposer /cancel ou /lots) nécessite la mise à jour explicite de tests/test_routes_registry.py.
- **Pourquoi (justification téléologique)** : Empêche toute dérive silencieuse de la surface d'API déclarée, mais crée actuellement un décalage avec MedStockApi.cancel() et MemStore.put_lot().
- **À FAIRE (dans l'esprit du code)** :
  - Mettre à jour conjointement src/api.py::ROUTES, README.md et tests/test_routes_registry.py lors de l'ajout d'un endpoint.
- **À PROSCRIRE (source de dette / violation)** :
  - Ajouter une route à src/api.py::ROUTES sans réviser le garde-fou fermé RoutesRegistryTest.
- **Éléments SRM associés** : `IMP-api-routes-tuple` (Constante src/api.py::ROUTES), `EVD-test-routes-registry` (Garde-fou de registre fermé RoutesRegistryTest.test_closed_route_surface), `GRT-closed-http-route-surface` (Surface fermée des 4 routes exposées dans api.ROUTES)
- **Ancrage dépôt** : `tests/test_routes_registry.py`:5-8, `src/api.py`:7-7

## 2. Modèle Domaine, Types et Arithmétique

### `CNV-exact-decimal-or-integer-dosage-requirement` — Exigence de représentation exacte des dosages (non respectée par float)
- **Statut** : `EXPLICITE — Spécifié normativement`
- **Périmètres concernés** : `src/store.py`, `src/proc_q.py`, `src/api.py`
- **Règle impérative** : Les quantités pharmaceutiques ne doivent subir aucune perte de milligrammes ; l'usage actuel de float binaire et la troncature < 1e-6 doivent être remplacés par Decimal ou des entiers en microgrammes/milligrammes.
- **Pourquoi (justification téléologique)** : Les flottants IEEE-754 et le seuil 1e-6 introduisent des erreurs cumulatives et des effacements silencieux incompatibles avec la précision posologique.
- **À FAIRE (dans l'esprit du code)** :
  - Utiliser decimal.Decimal ou une unité entière indivisible (ex. microgrammes) et rejeter qty <= 0.
- **À PROSCRIRE (source de dette / violation)** :
  - Convertir les dosages en float() ou forcer silencieusement rem < 1e-6 à 0.0.
- **Éléments SRM associés** : `DSN-inmemory-float-store` (Stockage mémoire flottant avec seuil d'écrasement à zéro 1e-6), `IMP-store-memstore` (Classe src/store.py::MemStore), `GRT-exact-milligram-precision` (Précision exacte des dosages sans perte de milligrammes)
- **Ancrage dépôt** : `README.md`:7-7, `src/store.py`:11-25

## 4. Asynchronisme, Concurrence et Cohérence de Lecture

### `CNV-cache-invalidation-on-stock-mutation` — Invalidation par molécule de StockCache sur toute mutation de stock
- **Statut** : `IMPLICITE — Idiome du code à préserver`
- **Périmètres concernés** : `src/api.py`, `src/store.py`, `src/cache_sync.py`
- **Règle impérative** : Toute mutation de MemStore.lots affectant le stock disponible d'une molécule doit appeler self.cache.invalidate(drug) (actuellement violé par cancel() et put_lot()).
- **Pourquoi (justification téléologique)** : StockCache est une projection dérivée non autoritaire ; oublier une invalidation introduit jusqu'à 300s de données périmées.
- **À FAIRE (dans l'esprit du code)** :
  - Invalider self.cache.invalidate(drug) après reserve(), cancel(), override_expiry() et toute création de lot.
- **À PROSCRIRE (source de dette / violation)** :
  - Muter MemStore.lots directement (via put_lot ou cancel_res) en contournant l'invalidation du cache.
- **Éléments SRM associés** : `DSN-ttl-stock-cache` (Cache de lecture par molécule à TTL 300s et invalidation sélective), `IMP-api-cancel` (Méthode MedStockApi.cancel), `IMP-store-memstore` (Classe src/store.py::MemStore), `FND-contradiction-stale-cache-realtime-visibility` (Contradiction haute : cache obsolète jusqu'à 300s sur cancel(), put_lot() et expiration)
- **Ancrage dépôt** : `src/api.py`:23-48

## 5. Sécurité, Identification et Confidentialité

### `CNV-pharmacist-role-guard-pattern` — Garde RBAC explicite `if role != 'PHARMACIST': raise PermissionError`
- **Statut** : `EXPLICITE — Spécifié normativement`
- **Périmètres concernés** : `src/api.py`
- **Règle impérative** : Chaque opération sensible (dispense, override_expiry) doit rejeter immédiatement tout appelant dont role != 'PHARMACIST' avant toute mutation d'état (actuellement violé dans override_expiry).
- **Pourquoi (justification téléologique)** : Assure la séparation des privilèges cliniques définie dans README.md avant toute écriture dans MemStore.
- **À FAIRE (dans l'esprit du code)** :
  - Exécuter `if role != 'PHARMACIST': raise PermissionError('PHARMACIST_REQUIRED')` en première instruction de dispense() et override_expiry().
- **À PROSCRIRE (source de dette / violation)** :
  - Conserver le paramètre `role` pour compatibilité de signature sans le vérifier.
- **Éléments SRM associés** : `DSN-partial-role-guard` (Garde de rôle PHARMACIST partielle (active sur dispense, absente sur override_expiry)), `IMP-api-dispense` (Méthode MedStockApi.dispense), `IMP-api-override-expiry` (Méthode MedStockApi.override_expiry), `GRT-pharmacist-role-enforcement` (Restriction des opérations dispense et override-expiry au rôle PHARMACIST)
- **Ancrage dépôt** : `README.md`:9-15, `src/api.py`:32-48

## 6. Assemblage Runtime, Budgets Ressources et Configuration

### `CNV-explicit-unix-timestamp-injection` — Injection explicite de l'horloge en secondes UNIX (now_ts: int)
- **Statut** : `IMPLICITE — Idiome du code à préserver`
- **Périmètres concernés** : `src/api.py`, `src/proc_q.py`, `src/cache_sync.py`
- **Règle impérative** : Les opérations dépendant du temps (get_stock, reserve, StockCache.get/put) reçoivent un entier now_ts en paramètre au lieu d'appeler time.time().
- **Pourquoi (justification téléologique)** : Rend la logique temporelle déterministe et testable sans patcher l'horloge système, mais n'est pas appliqué à dispense() qui ignore le temps.
- **À FAIRE (dans l'esprit du code)** :
  - Passer now_ts: int explicitement à toutes les opérations sensibles à la péremption (y compris dispense).
- **À PROSCRIRE (source de dette / violation)** :
  - Mélanger time.time() interne et now_ts injecté, ou omettre now_ts sur une opération soumise à péremption.
- **Éléments SRM associés** : `IMP-api-get-stock` (Méthode MedStockApi.get_stock), `IMP-api-reserve` (Méthode MedStockApi.reserve), `IMP-api-dispense` (Méthode MedStockApi.dispense), `ASM-monotonic-external-clock` (Horodatage now_ts externe cohérent et monotone en secondes UNIX)
- **Ancrage dépôt** : `src/api.py`:15-26, `src/cache_sync.py`:10-21
