# État d'Avancement et Protocole de Reprise (`STATE.md`)

Dernière mise à jour : `2027-01-01T08:25+01:00`
Statut global : **`ALL_5_PHASES_COMPLETED`**
Dépôt cible étudié : `/Users/julien.guezennec/Dev/projects/pocoma`
- `HEAD` Git : `f52ac322e1cb28ccb6eadf6d0340508d9a597c4e`
- Overlay local préexistant (2026-12-01) : 22 fichiers modifiés + `docs/v3/S1-00_Global_Intent_Uniqueness_Report.md`
- Empreinte SHA-256 d'intégrité `(HEAD + status + diff)` : `d207d92edf51f6ad0c33285b42727830b410693207d012d5007f8b91274970f9` (**lecture seule stricte vérifiée de bout en bout**)

---

## Vue synthétique des phases

| Phase | Intitulé | Statut | Jalon associé |
| :--- | :--- | :--- | :--- |
| **Cadrage** | Plan directeur scientifique et technique | `DONE` | Plan approuvé |
| **Phase 1** | Analyse conceptuelle & Métamodèle générique SRM v1.2 | `DONE` | Jalon H1 (+ DC-6, DC-7) |
| **Phase 2** | Méthodologie d'analyse, Brigade d'agents & Validateur formel | `DONE` | Jalon H1 (+ DC-6, DC-7) |
| **Phase 3** | Expérimentation sur POCOMA (Descendante × Ascendante × Preuves) | `DONE` | Jalon H2 (Option A exécutée) |
| **Phase 4** | Navigateur expérimental piloté par le modèle (`prototype/`) | `DONE` | Clôture |
| **Phase 5** | Évaluation critique & Trajectoire d'industrialisation | `DONE` | Clôture |
| **Extension MCP** | Serveur MCP V1 (`solution-representation-mcp`) + Guidelines + Expérience A/B complète (Plans + Implémentations isolées) | `DONE` | `DC-8` validé (`3/3` tests `stdio` PASS, `50/50` ArchUnit sur `impl-A` et `impl-B`, rapport A/B final) |
| **Généralisation & Garde-fous** | Scanner générique de registres fermés (`scan_closed_set_guards.py`) + banc d'essai legacy opaque (`MedStock-Legacy`) | `DONE` | `6/6` pièges détectés (+4 bonus), MCP + Guidelines validés hors POCOMA |

---

## Liste de contrôle des critères d'acceptation

### Phase 1 — Analyse conceptuelle (`DONE`)
- [x] `P1-CA1` : Analyse critique des hypothèses fondatrices ([model/01-critical-analysis-and-state-of-the-art.md](model/01-critical-analysis-and-state-of-the-art.md)).
- [x] `P1-CA2` : Rapprochement rigoureux et différenciant avec les 8 disciplines existantes ([model/01-critical-analysis-and-state-of-the-art.md](model/01-critical-analysis-and-state-of-the-art.md)).
- [x] `P1-CA3` : Spécification normative SRM v1.2 ([model/02-metamodel-specification.md](model/02-metamodel-specification.md)) et JSON Schema Draft 2020-12 ([model/schema/solution-representation.schema.json](model/schema/solution-representation.schema.json)).
- [x] `P1-CA4` : Artefact conceptuel interactif fonctionnel ([model/metamodel-explorer.html](model/metamodel-explorer.html)).

### Phase 2 — Méthodologie d'analyse (`DONE`)
- [x] `P2-CA1` : Démarche reproductible à partir de sources hétérogènes ([methodology/01-analysis-methodology.md](methodology/01-analysis-methodology.md)).
- [x] `P2-CA2` : Spécification des 6 agents spécialisés ([agents/brigade-specification.md](agents/brigade-specification.md) + `agents/00..05-*.md`).
- [x] `P2-CA3` : Validateur formel, sémantique et de conjonction SRM v1.2 testé unitairement (`7/7 PASS` — [model/tools/validate_model.py](model/tools/validate_model.py), [model/tools/test_validate_model.py](model/tools/test_validate_model.py)).
- [x] `P2-CA4` : Méthode formelle de confrontation Intentions × Implémentation × Preuves ([methodology/02-confrontation-protocol.md](methodology/02-confrontation-protocol.md)).

### Phase 3 — Expérimentation sur POCOMA (`DONE`)
- [x] `P3-CA1` : Inventaire des sources, filtrage de `target/` et gel SHA + overlay `S1-00` ([analyses/pocoma/00-source-inventory.json](analyses/pocoma/00-source-inventory.json)).
- [x] `P3-CA2` : Analyses descendante ([01-top-down-analysis.json](analyses/pocoma/01-top-down-analysis.json)), ascendante ([02-bottom-up-analysis.json](analyses/pocoma/02-bottom-up-analysis.json)) et probatoire ([03-evidence-assessment.json](analyses/pocoma/03-evidence-assessment.json)) menées indépendamment + contre-exemples ([05-counter-examples-audit.json](analyses/pocoma/05-counter-examples-audit.json)).
- [x] `P3-CA3` : Modèle consolidé SRM v1.2 [analyses/pocoma/model/pocoma-solution-model.json](analyses/pocoma/model/pocoma-solution-model.json) (`252` nœuds, `535` relations, `4` scénarios causaux) validé à 100 % (`0` erreur) par `validate_model.py --verify-source-paths`.
- [x] `P3-CA4` : Approfondissement chirurgical de la *fidélité des positions comptables* et des *garanties des traitements asynchrones* ([analyses/pocoma/04-confrontation-and-deep-dives.md](analyses/pocoma/04-confrontation-and-deep-dives.md)).
- [x] `P3-CA5` : Registre des lacunes, contradictions, hypothèses implicites, angles morts de preuve et évaluation critique de la sortie ([analyses/pocoma/06-phase3-value-and-metamodel-critique.md](analyses/pocoma/06-phase3-value-and-metamodel-critique.md)).

### Phase 4 — Navigateur expérimental (`DONE`)
- [x] `P4-CA1` : Prototype web (`prototype/index.html`, `prototype/src/`) alimenté dynamiquement par JSON (0 identifiant POCOMA codé en dur, vérifié par `node --test prototype/tests/graphEngine.test.mjs`, `3/3 PASS`, + chargement du modèle témoin clinique hors domaine).
- [x] `P4-CA2` : Navigation multi-entrées (finalité, responsabilité, garantie, mécanisme, élément de code filtrable par `CAUSAL_ANCHOR`, plus recherche globale).
- [x] `P4-CA3` : Vue explicative en 3 volets (*Pourquoi il existe / Propriétés & Rôle causal / Preuves & Provenance*) + graphe SVG de voisinage cliquable.
- [x] `P4-CA4` : Radar épistémique dédié (`UNKNOWN`, `CONTRADICTED`, anomalies, overlay non commis), explorateur des 4 parcours causaux SRM v1.2 et simulateur *Blast Radius* différenciant impact constitutif vs optimisation. *(Note : inspection live dans Chrome non exécutable sur ce poste faute de débogage distant Chrome activé ; syntaxe JS, tests unitaires du moteur et service HTTP local vérifiés à 100 %.)*

### Phase 5 — Évaluation (`DONE`)
- [x] `P5-CA1` : Évaluation empirique du modèle et de la méthodologie à partir des difficultés rencontrées ([analyses/evaluation/01-methodological-evaluation-and-roadmap.md](analyses/evaluation/01-methodological-evaluation-and-roadmap.md)).
- [x] `P5-CA2` : Délimitation explicite de ce que le dispositif établit/vérifie vs ce qu'il ne permet pas d'établir.
- [x] `P5-CA3` : Propositions d'améliorations (SRM v2) et trajectoire d'industrialisation (extraction hybride AST/LLM, portes CI de dérive épistémique et serveur MCP `solution-representation-mcp`).
