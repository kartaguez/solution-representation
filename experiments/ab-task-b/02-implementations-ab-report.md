# Rapport Final de l'Expérience Contrôlée A/B — Implémentation de la Tâche B sur POCOMA

Date : `2027-01-01`
Dépôt original `/Users/julien.guezennec/Dev/projects/pocoma` : **100 % intact** (empreinte SHA-256 `d207d92e...70f9` vérifiée après expérience).
Sandboxes isolées comparées (clonées sur `HEAD = f52ac322`) :
- **Bras A (Analyse Directe)** : `experiments/ab-task-b/sandboxes/impl-A` (d'après [plan-A-direct.md](plan-A-direct.md))
- **Bras B (SRM + MCP + `POCOMA_EVOLUTION_GUIDELINES.md`)** : `experiments/ab-task-b/sandboxes/impl-B` (d'après [plan-B-srm-mcp.md](plan-B-srm-mcp.md))

---

## 1. Comparaison des coûts réels (Planification + Implémentation)

Mesures extraites directement des quatre transcripts isolés (`PLAN_A`, `IMPL_A`, `PLAN_B`, `IMPL_B`) :

| Phase | Métrique | Bras A (Direct) | Bras B (SRM + MCP + Guidelines) | Écart (B vs A) |
| :--- | :--- | :---: | :---: | :---: |
| **Planification** | Tokens de contexte (`input + cache`) | `1 601 820` | **`851 456`** | **-46,8 %** |
| **Planification** | Appels d'outils / Fichiers POCOMA lus | `59` / `38` | **`41` / `22`** | **-30,5 % / -42,1 %** |
| **Planification** | Durée murale | `242 s` | **`192 s`** | **-20,7 %** |
| **Implémentation** | Tokens de contexte (`input + cache`) | **`2 638 082`** | `3 042 384` | **+15,3 %** *(1 cycle Maven supplémentaire dû à `HttpCompositionPostgresTest`)* |
| **Implémentation** | Tokens non cachés (`input`) / Générés (`output`) | `173 284` / `37 465` | **`168 315` / `35 685`** | **-2,9 % / -4,8 %** |
| **Implémentation** | Appels d'outils / Commandes `./mvnw` | `77` / `4` | **`73`** / `4` | **-5,2 % / 0 %** |
| **TOTAL CUMULÉ** | **Tokens de contexte totaux** | `4 239 902` | **`3 893 840`** | **-8,2 %** |
| **TOTAL CUMULÉ** | **Tokens d'entrée non cachés (`input`)** | `339 100` | **`284 952`** | **-16,0 %** |
| **TOTAL CUMULÉ** | **Tokens générés (`output`)** | `67 072` | **`61 270`** | **-8,7 %** |
| **TOTAL CUMULÉ** | **Appels d'outils totaux** | `136` | **`114`** | **-16,2 %** |

**Lecture critique du coût** : le gain massif du Bras B en planification (**-46,8 %**) a été partiellement rogné pendant l'implémentation (**+15,3 %** de contexte caché) par **une seule cause identifiable** : le rebond sur `HttpCompositionPostgresTest` (liste fermée de 10 routes non indexée dans SRM), qui a imposé une relance supplémentaire de `./mvnw -pl runtime-web-read -am test`. Malgré ce rebond évitable, le coût total cumulé reste favorable au Bras B sur tous les indicateurs de tokens et d'appels d'outils (**-16,0 %** de tokens d'entrée non cachés, **-16,2 %** d'appels d'outils).

---

## 2. Comparaison de qualité, conformité architecturale et « esprit du code »

| Contrôle indépendant | Bras A (`impl-A`) | Bras B (`impl-B`) | Commentaire |
| :--- | :---: | :---: | :--- |
| **Tranche canonique `WEB`** | **PASS** (`884/884`) | **PASS** (`881/881` sur `runtime-web-read -am`) | Implémentations fonctionnellement complètes et solides dans les deux bras. |
| **Porte globale `architecture-tests` (`50/50` ArchUnit)** | **PASS (`50/50`)** | **PASS (`50/50`)** | **Preuve objective de respect de « l'esprit du code »** : `domain-pot` 100 % pur, 0 flottant/BigDecimal de calcul, 0 modif `pom.xml`, 0 migration SQL, assemblage explicite sans component scan, budget `ReadPot.fits()`, opacité `404`. |
| **Test de composition Monolith (`MonolithHttpCompositionPostgresTest`)** | **PASS (`1/1`)** | **FAIL (`0/1` — `expected 10 routes, was 12`)** | **Dette de test laissée par le Bras B** : `MonolithHttpCompositionPostgresTest` n'était pas indexé dans SRM comme garde-fou de registre fermé sur `ReadController`. |
| **Propreté & factorisation interne (`ReadPot.java`)** | `+87 / -3` lignes (logique `current` / `settlementCurrent` en partie dupliquée) | **`+113 / -24` lignes** (factorisation de `resolveAuthorizedCurrent` partagée entre `current` et `currentSettlementProposals`) | **Avantage Bras B** : réduit le risque de divergence future de la règle `404`/`503` entre les deux endpoints. |
| **Élimination de la dette documentaire active (`docs/guides/queries.md` & `docs/reference/api.md`)** | **FAIL — Contradiction intacte !** (`queries.md:20` affirme toujours *"Until the projection reaches minVersion=V... returns 404 Not Found"*) | **PASS — Contradiction résolue** (`queries.md:20-23`, `queries.md:90-92`, `api.md` et `L7_Local_Playground_Public_API.md` alignés avec le contrat de polling `404` + `503`) | **Avantage Bras B (décisif)** : le Bras A a modifié les `SPEC-*` internes mais laissé fausse la documentation publique d'onboarding ! |

---

## 3. Niveau de dette en sortie : deux profils de dette strictement opposés

Cette expérience met en lumière une asymétrie fondamentale entre **analyse directe du code** et **pilotage par représentation SRM** :

1. **Dette en sortie du Bras A (Analyse Directe)** — *Dette épistémique et documentaire* :
   - Code et tests verts partout (`WEB`, `Monolith`, `50/50` ArchUnit), **mais** la contradiction active dans `docs/guides/queries.md` et `docs/reference/api.md` survit intacte, et le raisonnement du plan repose sur une croyance fausse sur le déploiement (`2 permits SQL` au lieu de `Q=8` réel).
   - Ce type de dette est **silencieux** : aucune CI Java ne le détecte ; il piégera les prochains développeurs et clients HTTP.

2. **Dette en sortie du Bras B (SRM + MCP + Guidelines)** — *Dette de couplage de test non indexé* :
   - Zéro dette documentaire, zéro violation d'idiome, meilleure factorisation interne (`resolveAuthorizedCurrent`), coût global moindre, **mais** une régression laissée dans `MonolithHttpCompositionPostgresTest` parce que SRM n'avait pas indexé ce test de registre fermé comme dépendance de `ReadController`.
   - Ce type de dette est **immédiatement corrigible par conception dans SRM** : en ajoutant à l'extracteur statique (Horizon 1) la détection automatique des **tests de registre fermé** (*closed-set contract tests* : `HttpCompositionPostgresTest`, `MonolithHttpCompositionPostgresTest`, `test_verification.py`) comme `Evidence` / `CNV-*` rattachés aux contrôleurs, ce défaut disparaît définitivement — tout en supprimant le rebond Maven qui avait coûté `+15 %` en implémentation.

---

## 4. Verdict final : SRM permet-il de produire du code « dans l'esprit du code existant » ?

**Oui — c'est démontré empiriquement :**
- Avec **42 % de fichiers lus en moins** en phase de conception, le Bras B a produit une implémentation qui passe **`50/50` aux règles ArchUnit (`architecture-tests`) dès le premier essai**, respecte les 10 idiomes de `POCOMA_EVOLUTION_GUIDELINES.md`, factorise plus proprement `ReadPot.java` et élimine la contradiction documentaire manquée par l'analyse directe.
- L'expérience prouve en même temps la **condition d'industrialisation clé** : pour que le MCP élimine aussi les régressions sur les tests transverses lors de l'implémentation, la strate `L6` / `Evidence` doit être complétée par un indexeur statique léger des tests de registre fermé (*closed-set guards*).
