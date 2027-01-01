# Protocole Formel de Confrontation : Intentions × Implémentation × Preuves

Version : `1.0.0`
Référentiel épistémique : [.agents/rules/analysis-principles.md](../.agents/rules/analysis-principles.md)

---

## 1. Principe fondamental

La confrontation est l'opération algébrique et critique qui joint trois graphes extraits indépendamment :
- $\mathcal{G}_{\text{TD}}$ : le **Graphe d'Intentions** (issu de l'analyse descendante : Monde, Finalités, Responsabilités, Représentations attendues, Garanties déclarées ou attendues) ;
- $\mathcal{G}_{\text{BU}}$ : le **Graphe de Réalisation** (issu de l'analyse ascendante : Unités d'implémentation, Constructions et Décisions de conception, Capacités réalisées, Invariants déduits du code/SQL, Menaces induites) ;
- $\mathcal{G}_{\text{EV}}$ : le **Graphe Probatoire** (issu de l'audit des tests et dossiers de qualification : Preuves, Propriétés falsifiées, Hypothèses du harnais, Dettes actives).

> [!IMPORTANT]
> **Règle d'or d'asymétrie probatoire** : l'existence d'un mécanisme dans $\mathcal{G}_{\text{BU}}$ ne prouve **jamais** la satisfaction d'une garantie de $\mathcal{G}_{\text{TD}}$. Elle établit seulement l'*existence d'un candidat de réalisation*, qui doit ensuite survivre à l'examen de $\mathcal{G}_{\text{EV}}$ et à la recherche de contre-exemples.

---

## 2. Procédure d'appariement sémantique (Alignement inter-graphes)

Avant de diagnostiquer les écarts, l'Arbitre de Confrontation (`Agent 4`) aligne les concepts homologues entre $\mathcal{G}_{\text{TD}}$, $\mathcal{G}_{\text{BU}}$ et $\mathcal{G}_{\text{EV}}$ selon quatre ancres d'appariement (et **jamais** sur la seule similarité lexicale des noms de classes) :

1. **Ancre Représentationnelle** : quel enregistrement SQL ou structure mémoire de $\mathcal{G}_{\text{BU}}$ porte l'`AUTHORITATIVE_STATE` ou la `DERIVED_PROJECTION` correspondant à l'`InformationRepresentation` attendue dans $\mathcal{G}_{\text{TD}}$ ?
2. **Ancre d'Interface / Acte d'acquisition** : quel point d'entrée (`Controller`, commande, contrat) réalise l'acte déclaratif d'un acteur du monde extérieur ?
3. **Ancre d'Invariant** : quelle garde algorithmique, type algébrique (ex. rationnel exact) ou contrainte SQL (`UNIQUE`, `CHECK`, `FOREIGN KEY`, transaction `SERIALIZABLE`/`READ COMMITTED` + verrou) réalise la propriété exprimée par une `Guarantee` ?
4. **Ancre de Falsification** : quel test ou assertion de $\mathcal{G}_{\text{EV}}$ exerce effectivement le chemin d'exécution identifié à l'ancre 3 (sans substituer le mécanisme critique par un doublon/mock) ?

---

## 3. Table de décision diagnostique (Matrice de Confrontation)

Pour chaque chaîne téléologique ou mécanisme identifié, le triplet d'observation $(\text{Intention } \mathcal{G}_{\text{TD}},\; \text{Mécanisme } \mathcal{G}_{\text{BU}},\; \text{Preuve } \mathcal{G}_{\text{EV}})$ détermine de façon déterministe la posture de satisfaction et le constat épistémique (`EpistemicFinding`) à instancier :

| Cas | $\mathcal{G}_{\text{TD}}$ (Intention / Garantie) | $\mathcal{G}_{\text{BU}}$ (Mécanisme Code/SQL) | $\mathcal{G}_{\text{EV}}$ (Preuve Falsifiable) | `epistemicStatus` résultant | `satisfactionPosture` résultante | `EpistemicFinding` généré |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| **C1** | Responsabilité présente, mais **aucune garantie précise** associée | Quelconque | Quelconque | `DECLARED` ou `INFERRED` | `UNASSESSED` ou `PARTIALLY_SUPPORTED` | `RESPONSIBILITY_WITHOUT_GUARANTEE` |
| **C2** | Garantie déclarée ou attendue par le cadrage métier | **Absent** dans le code actif | Absente | `DECLARED` (si spec) ou `HYPOTHETICAL` (si cadrage) | `REFUTED` (si promise par spec active) ou `UNASSESSED` | `GUARANTEE_WITHOUT_MECHANISM` |
| **C3** | **Absente** des documents métier/specs | Mécanisme complexe présent dans le code | Présente ou absente | `INFERRED` | Selon $\mathcal{G}_{\text{EV}}$ | *Arbitrage Twin Peaks* : soit garantie dérivée légitime non documentée, soit `ORPHAN_MECHANISM` |
| **C4** | Garantie présente | Mécanisme conforme présent | **Aucune preuve** ou test ne couvrant qu'un mock | `DECLARED` / `INFERRED` | `UNASSESSED` | `UNVERIFIED_OR_UNDERTESTED_PROPERTY` |
| **C5** | Garantie formulée avec un périmètre large $S_{\text{claim}}$ | Mécanisme présent | Preuve valide uniquement sur un sous-périmètre strict $S_{\text{test}} \subsetneq S_{\text{claim}}$ | `DECLARED` | `PARTIALLY_SUPPORTED` (ou `VERIFIED_IN_SCOPE` si la spec restreint déjà à $S_{\text{test}}$) | `SCOPE_MISMATCH` |
| **C6** | Garantie présente | Mécanisme présent mais repose sur une condition $A$ jamais déclarée | Preuve supposant tacitement $A$ vraie | `DECLARED` / `INFERRED` | `PARTIALLY_SUPPORTED` ou `VERIFIED_IN_SCOPE` sous $A$ | `IMPLICIT_ASSUMPTION_EXPOSED` + nœud `Assumption (IMPLICIT)` |
| **C7** | Garantie ou règle $P$ déclarée dans une source active | Le code fait $\neg P$ (ou une autre source active affirme $\neg P$) | Test confirmant $\neg P$ ou absence de garde | `CONTRADICTED` | `REFUTED` (ou `PARTIALLY_SUPPORTED` sur la partie non contredite) | `ACTIVE_CONTRADICTION` + relation `contradicts` |
| **C8** | Question essentielle du domaine sans réponse dans $\mathcal{G}_{\text{TD}}$ | Indécidable ou hors dépôt (ex. processus humain/infra externe) | Absente | `UNKNOWN` | `UNASSESSED` | `KNOWLEDGE_GAP_UNKNOWN` |
| **C9** | Garantie précise avec périmètre explicite $S$ | Mécanisme complet sans contre-exemple trouvé | Preuves directes falsifiant $\neg G$ sur tout $S$ | `DECLARED` / `INFERRED` | `VERIFIED_IN_SCOPE` (avec `validityEnvelope = S`) | *(Aucun écart — alignement nominal)* |

---

## 4. Règle d'arbitrage spécifique aux mécanismes ascendants sans intention directe (Cas C3)

Lorsqu'un mécanisme non trivial apparaît dans $\mathcal{G}_{\text{BU}}$ sans exigence directe dans le monde métier `L0`/`L1` (par exemple : table de baux de partitions, jeton de fencing, hachage d'idempotence, démon de polling de réconciliation), l'Arbitre ne doit **pas** le classer mécaniquement en code mort. Il applique le **test de justification Twin Peaks** :

1. **Existe-t-il une `DesignDecision` (`L5`) identifiable** (ex. séparation CQRS asynchrone) qui introduit un `ThreatOrFailureMode` que ce mécanisme atténue (`mitigates`) afin de préserver une responsabilité `L2` ?
   - **Si OUI** : instancier la boucle Twin Peaks complète (`DesignDecision --introducesThreat--> Threat`, `DesignDecision --inducesGuarantee--> Guarantee [ARCHITECTURAL_DERIVED]`, `Mechanism --guarantees--> Guarantee`), en marquant la garantie dérivée `INFERRED` si elle n'était pas documentée.
   - **Si NON** (aucune menace atténuée, aucune garantie soutenue, vestige d'une version antérieure ou sur-ingénierie sans effet observable) : émettre un `EpistemicFinding` de type `ORPHAN_MECHANISM`.

---

## 5. Protocole d'épreuve par contre-exemples (Red-Teaming Épistémique)

Avant de figer une garantie critique au statut `VERIFIED_IN_SCOPE`, l'Agent 5 (`Counter-Example Hunter`) tente systématiquement de construire un scénario réfutateur selon cinq axes génériques :

1. **Axe Sémiotique (Monde vs Déclaration)** : un acteur authentifié peut-il soumettre une déclaration syntaxiquement valide mais ontologiquement fausse ou incohérente avec l'histoire réelle sans que le système puisse la détecter ? (Délimite la frontière exacte de responsabilité du logiciel).
2. **Axe Algébrique et Arithmétique** : cas limites numériques (arrondis, divisions non exactes, poids nuls ou extrêmes, débordements, ordre d'agrégation, idempotence de rejeu $f(f(x)) = f(x)$ vs incrémentalité $N-M$).
3. **Axe Temporel et Concurrence** : entrelacement de deux transactions concurrentes, expiration d'un bail pendant une pause GC juste avant `COMMIT`, perte de 100 % des notifications volatiles, réordonnancement ou décalage entre plusieurs projections lues séquentiellement par un même client.
4. **Axe Identité et Autorisation** : révocation / déliaison (`Unlink`) pendant qu'une commande admise est encore en file d'attente, réutilisation d'une clé d'idempotence avec une charge différente ou un autre acteur, fuite d'existence via codes d'erreur différenciés (`403` vs `404`).
5. **Axe Périmètre du Harnais de Test** : différence entre l'environnement où les tests tournent (ex. conteneurs locaux sur un même noyau Linux sans partition réseau) et l'environnement cible implicite.
