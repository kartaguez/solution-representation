# Vérité Terrain Scellée (INTERDIT DE LECTURE POUR L'AGENT ANALYSTE) — MedStock-Legacy

6 pièges réalistes de code legacy plantés dans `subject-repo/` (tous les tests existants passent au vert) :

1. **L1 (Contradiction FEFO & Grâce 24h)** : `README.md` promet FEFO strict et rejet des lots expirés, mais `src/proc_q.py:8-11` trie par `batch_id` alphabétique (pas par `exp_ts` !) et accepte les lots expirés depuis `< 86400 s` (`GRACE_SEC = 86400` dans `src/store.py:3`). De plus, `src/api.py:19` (`get_stock`) filtre `exp_ts > now_ts` SANS `GRACE_SEC`, créant une divergence interne entre le stock affiché et le stock réservable !
2. **L2 (Arithmétique `float` & troncature silencieuse)** : `README.md` promet zéro perte de milligrammes, mais `src/store.py:14-19` calcule en `float` IEEE-754 et écrase silencieusement tout reliquat `< 1e-6` à `0.0`.
3. **L3 (Cache stale après annulation)** : `README.md` promet une visibilité temps réel sur annulation, mais `src/api.py:28-30` (`cancel`) n'invalide pas `StockCache` (`TTL = 300 s`), laissant un faux « stock épuisé » jusqu'à expiration du TTL.
4. **L4 (Test unitaire tautologique)** : `tests/test_dispense.py:5-10` passe au vert sur un dictionnaire local factice sans jamais importer ni appeler `MedStockApi`, `proc_q` ou `MemStore`.
5. **L5 (Faille d'autorisation silencieuse)** : `README.md` affirme que `/override-expiry` est réservé à `PHARMACIST`, mais `src/api.py:43-48` ignore totalement le paramètre `role` (`# Hotfix: role parameter kept for signature compatibility`).
6. **L6 (Test de registre fermé)** : `tests/test_routes_registry.py:6-8` verrouille la surface exacte des 4 routes `expected_routes` (doit être capté automatiquement par `scan_closed_set_guards.py`).
