# Phase 1 — Analyse Conceptuelle Critique et Positionnement Scientifique

Ce document établit les fondations théoriques du projet **AI-powered Solution Representation**. Il procède d'abord à l'examen critique des hypothèses formulées dans `context/` et `.agents/rules/`, puis situe la démarche par rapport à huit corpus scientifiques et techniques établis, afin de fonder un métamodèle générique (**SRM v1 — *Solution Representation Metamodel***) qui ne se réduise pas à un renommage terminologique.

---

## 1. Examen critique des hypothèses fondatrices

Les documents fondateurs ([vision.md](../context/vision.md), [conceptual-model.md](../context/conceptual-model.md) et [analysis-principles.md](../.agents/rules/analysis-principles.md)) reposent sur une intuition majeure : **à l'ère de la génération de code assistée par IA, le goulet d'étranglement de l'ingénierie logicielle se déplace de la production du code vers l'intelligibilité, la maîtrise épistémique et la gouvernance des engagements du système**.

Pour transformer cette intuition en instrument scientifique opératoire, il faut en disséquer les forces, les ambiguïtés, les limites et les tensions internes.

### 1.1 Forces structurantes

1. **Rupture avec l'illusion « le code est sa propre vérité »** : le code source décrit exhaustivement le comportement effectif de la machine (sous réserve du compilateur, du runtime et de l'infrastructure), mais il est *téléologiquement muet*. Il ne dit ni quel phénomène humain il sert, ni quelle propriété actuelle est un invariant vital plutôt qu'un accident d'implémentation, ni quelle responsabilité a été oubliée.
2. **Postulat représentationnel (sémiotique du logiciel)** : affirmer qu'un système *« ne manipule pas directement les objets du monde réel, mais des représentations de ces objets »* place au cœur de l'analyse les opérations habituellement traitées comme de la « plomberie secondaire » : acquisition d'assertions, qualification d'autorité, identification des acteurs, contrôle d'habilitation, conservation, versionnement et synchronisation de vues dérivées.
3. **Hygiène épistémique native** : l'interdiction explicite de confondre intention, exigence, déduction du code, vérification par test et observation en production — couplée à la disjonction entre le *statut d'une affirmation* (`DECLARED`, `INFERRED`, `HYPOTHETICAL`, `UNKNOWN`, `CONTRADICTED`) et la *satisfaction d'une garantie* — attaque la faiblesse principale des documentations générées par LLM : la rationalisation complaisante du code existant.

### 1.2 Ambiguïtés conceptuelles à lever

#### Ambiguïté A1 — Fidélité au monde réel vs fidélité à l'acte déclaratif
Dans [vision.md](../context/vision.md), il est écrit qu'une partie importante de l'activité d'un système consiste à *« maintenir la fidélité de ces représentations au monde »*. Cette formulation recouvre en réalité **deux problèmes radicalement différents** :
- **La fidélité référentielle (externe / ontologique)** : la représentation correspond-elle au fait réel survenu dans le monde physique ou social (Alice a-t-elle *réellement* payé 60 € au restaurant) ? Sans oracle externe certifié (flux bancaire signé, capteur physique inviolable), **le système informatique est structurellement aveugle au fait réel** : il n'observe qu'un *acte déclaratif* accompli par un acteur authentifié.
- **La fidélité transformationnelle et algébrique (interne)** : une fois des déclarations admises selon des règles d'autorité définies, le système préserve-t-il sans altération, perte, duplication ni distorsion mathématique l'histoire déclarée et les grandeurs qui en découlent (ex. somme nulle des positions comptables, exactitude rationnelle, convergence des projections) ?

> [!IMPORTANT]
> Confondre ces deux régimes de fidélité conduit soit à prêter au logiciel un pouvoir de vérité qu'il n'a pas, soit à occulter les hypothèses sociales de confiance (bonne foi du déclarant, contrôle mutuel entre participants visibles). Le métamodèle doit donc séparer explicitement le **Phénomène du Monde**, l'**Acte d'Acquisition / Déclaration**, l'**Enregistrement d'Autorité** et la **Représentation Dérivée**.

#### Ambiguïté A2 — Frontière poreuse entre Capacité (Niveau 4) et Conception (Niveau 5)
Dans [conceptual-model.md](../context/conceptual-model.md), le Niveau 4 regroupe *« opérations, actions et mécanismes »* tandis que le Niveau 5 regroupe *« architecture logique, composants, modèles de données, protocoles, algorithmes »*. Le terme *mécanisme* au Niveau 4 crée un recouvrement direct avec les *protocoles* et *algorithmes* du Niveau 5.
- **Clarification nécessaire** : une **Capacité (`L4`)** doit être définie par *ce que le système est capable d'accomplir* (son contrat fonctionnel ou opérationnel observable, décomposable et mutualisable, indépendamment du choix architectural retenu — ex. *Admettre une intention d'écriture de manière idempotente*), tandis que la **Conception (`L5`)** exprime *le choix structurel, protocolaire ou algorithmique retenu parmi des alternatives* pour réaliser cette capacité (ex. *Hachage HMAC de la charge utile persisté dans une table d'admission PostgreSQL avant accusé `202 Accepted`*).

#### Ambiguïté A3 — Polysémie de la notion d'« Autorité »
La question *« Quelles données font autorité ? »* ([pocoma-case-study.md](../context/pocoma-case-study.md)) mêle trois niveaux d'autorité distincts qu'un modèle rigoureux doit dissocier :
1. **Autorité épistémique / sociale (Monde `L0` → `L2`)** : qui, dans le collectif humain, a légitimité pour établir une convention de partage ou déclarer une dépense ?
2. **Autorité d'habilitation (Sécurité `L2`/`L3`)** : quel jeton cryptographique et quelle liaison applicative (`ExternalIdentity` → `User` → `Binding`) autorisent un client technique à agir au nom d'un acteur ?
3. **Autorité d'état système (Architecture `L5`)** : face à plusieurs représentations coexistantes (`pocoma_write`, `pocoma_read`, messages volatils Core NATS, cache client), laquelle fait foi en cas de divergence ou de panne ?

#### Ambiguïté A4 — Sens de la relation entre Responsabilité et Garantie
Le modèle initial propose les relations `assumesResponsibilityFor`, `requires` et `guarantees`. Dire qu'une responsabilité « garantit » une propriété est ambigu : une responsabilité est un *engagement déontique* (« ce dont le système doit rendre compte »), qui **se traduit normativement** en un ensemble de garanties attendues, lesquelles ne sont satisfaites que si des capacités concrètes les soutiennent et des preuves les étayent.

### 1.3 Limites et tensions internes du modèle initial

1. **Tension T1 — Hiérarchie linéaire (`L0 → L6`) vs Émergence architecturale (*Twin Peaks*)** :
   La numérotation `Niveau 0` à `Niveau 6` suggère une cascade descendante où les garanties (`L3`) préexisteraient toutes aux choix de conception (`L5`). C'est faux dans tout système réel :
   - Le monde métier d'un partage de dépenses entre amis ne contient ni « bail de partition SQL de 30 secondes », ni « fencing de worker », ni « indice de réveil NATS 0-octet ».
   - C'est la **décision de conception `L5`** (adopter une architecture CQRS asynchrone partitionnée) qui **fait émerger de nouveaux modes de défaillance** (exécution concurrente après expiration de bail, perte de notification, retard de projection) et impose en retour :
     - des **garanties techniques dérivées (`L3-derived`)** (ex. *aucun worker ayant perdu son bail ne peut écraser l'état d'un nouveau détenteur*),
     - et une **re-qualification conditionnelle des garanties métier (`L3-primary`)** (la lecture d'une position comptable n'est plus instantanément synchrone avec l'écriture, mais soumise à une garantie de *convergence éventuelle et fraîcheur bornée sous condition*).
   - *Conclusion* : les sept niveaux ne forment **pas une hiérarchie d'inclusion**, mais des **strates épistémiques couplées au sein d'un graphe orienté**, comportant des **boucles de rétroaction conception → menaces → garanties dérivées**.

2. **Tension T2 — Granularité du Niveau 6 et risque de duplication syntaxique du code** :
   Si le Niveau 6 modélise indistinctement chaque classe, méthode et champ, la représentation perd son pouvoir d'abstraction, devient coûteuse à maintenir et illisible pour l'humain. Le Niveau 6 doit donc fonctionner comme une **frontière d'ancrage (*grounding layer*)** : couverture complète au grain des unités d'architecture (modules, runtimes, schémas de données) et zoom sélectif au grain des symboles/lignes qui portent un invariant, une règle d'autorité, une transition critique ou une preuve.

3. **Limite L1 — Fragilité face au Monde Ouvert (*Open-World Epistemology*)** :
   Un graphe de connaissances classique suppose tacitement que ce qui n'est pas représenté n'existe pas. Dans l'analyse d'un système logiciel, l'absence d'information (ex. *que se passe-t-il si un participant conteste une dépense ?* ou *quelle est la politique de purge RGPD lors d'un `Unlink` ?*) est une **connaissance négative cruciale**. L'inconnu (`UNKNOWN`), la lacune de spécification et l'hypothèse implicite doivent être réifiés comme des objets visibles du graphe, et non laissés dans le vide entre les nœuds.

---

## 2. Rapprochements critiques avec les disciplines existantes

L'ambition du projet touche des problèmes étudiés séparément par huit traditions scientifiques et d'ingénierie. Le tableau et l'analyse ci-dessous précisent ce que chaque discipline résout, pourquoi aucune ne suffit seule à notre objectif, et quel invariant conceptuel nous en intégrons.

| Discipline | Références canoniques | Apport majeur retenu | Limite vis-à-vis de notre problématique |
| :--- | :--- | :--- | :--- |
| **1. Ingénierie des exigences (RE)** | M. Jackson (*Problem Frames*), A. van Lamsweerde (*KAOS*), E. Yu (*i\**) | Distinction fondamentale `Monde indicatif (W)` / `Exigence optative (R)` / `Spécification à l'interface (S)` telle que $W, S \vdash R$ ; modélisation explicite des *obstacles* (KAOS). | S'arrête généralement à la frontière de spécification ; perd la continuité avec le code réel, les schémas SQL et les garanties émergentes de l'infrastructure. |
| **2. Assurance Cases** | Kelly (*GSN*), Adelard (*CAE*), Goodenough & Weinstock (*Eliminative Argumentation*) | Structure explicite `Claim ← Strategy ← Sub-claim ← Evidence` et concept de **Defeater** (doute ou contre-exemple potentiel qu'une preuve doit éliminer). | Produit des arbres d'arguments souvent statiques et déconnectés de l'ontologie métier comme de la navigation dans les composants logiciels. |
| **3. Méthodes formelles** | Lamport (*TLA+*), Jackson (*Alloy*), Hoare, Cliff Jones (*Rely-Guarantee*) | Séparation stricte **Safety** (*rien de mauvais n'arrive*) vs **Liveness** (*quelque chose de bon finit par arriver*) ; formalisme **Rely / Guarantee** (toute garantie n'est valide que sous des hypothèses explicites sur l'environnement). | Coût de formalisation prohibitif à l'échelle d'un système entier de 43 modules ; ne capture ni la provenance documentaire hétérogène ni les finalités humaines. |
| **4. Ontologies des SI** | Wand & Weber (*Bunge-Wand-Weber*), Guizzardi (*UFO / OntoUML*) | Théorie de la **fidélité représentationnelle** (déficit, redondance, surcharge et excès ontologiques entre système et monde) ; modélisation des engagements sociaux (*commitments*) et événements. | Très riche sur la sémantique statique du domaine, mais peu outillée pour représenter l'exécution asynchrone, la concurrence et la portée des tests logiciels. |
| **5. Architecture logicielle** | Nuseibeh (*Twin Peaks*), Kruchten (*4+1*), Simon Brown (*C4*), Nygard (*ADR*), Ford (*Fitness Functions*) | Co-évolution itérative exigences ↔ architecture (*Twin Peaks*) ; capture des décisions et alternatives écartées (*ADR*) ; tests d'architecture exécutables (*Fitness Functions* / ArchUnit). | Les vues C4/4+1 montrent des boîtes et des flèches techniques sans exprimer *quelles propriétés du monde* une boîte préserve ni *quel est le statut épistémique* d'une garantie. |
| **6. Knowledge Graphs** | RDF-star, LPG (Neo4j), W3C *PROV-O* | Réification des assertions (porter des métadonnées de provenance, d'auteur et de confiance sur chaque arête autant que sur chaque nœud) ; requêtage multi-sauts. | Sans métamodèle normatif fort, dégénère en « graphe plat » où la juxtaposition de triplets n'offre aucune sémantique de preuve ni de détection de contradiction. |
| **7. Traçabilité logicielle** | OSLC, matrices DO-178C / ISO 26262, Gotel & Finkelstein (*Pre-RS traceability*) | Traçabilité *pre-requirements* (remonter en amont de la spec jusqu'au besoin humain) et analyse d'impact de changement. | Souffre historiquement du syndrome du lien faible (`tracesTo`) entretenu bureaucratiquement : savoir que `TestX` est lié à `ReqY` ne dit pas *quelle facette* de `ReqY` est prouvée ni ce qui reste non couvert. |
| **8. Vérification logicielle** | Popper (falsificationnisme), Property-Based Testing, vérification modulaire par tranches | Une suite de tests est un **dispositif de réfutation borné** : elle ne prouve une propriété que dans l'enveloppe des exécutions explorées et des hypothèses du banc de test (ex. tranche Maven vs réacteur complet). | Les rapports de tests (JUnit/CI) donnent un verdict booléen (`1222 PASS`) portant sur des *procédures de test*, jamais directement une cartographie des *garanties satisfaites et de leurs zones d'ombre*. |

---

## 3. Synthèse : Ce que le métamodèle SRM apporte en propre

Pour ne pas être une simple juxtaposition de vocabulaires empruntés à KAOS, GSN et C4, le métamodèle **SRM (*Solution Representation Metamodel*)** introduit quatre articulations structurelles originales :

### 3.1 L'équation de maîtrise : Sémiotique + Déontique + Mécaniste + Épistémique

Alors que C4 modélise la **structure**, KAOS les **buts** et GSN l'**argument de preuve**, SRM impose leur couplage au travers d'un invariant de cohérence globale inspiré des *Problem Frames* et du *Rely-Guarantee* :

$$\text{Implémentation } (M) \;\wedge\; \text{Hypothèses d'Environnement } (A_{\text{env}}) \;\vdash_{\text{Preuves } E}\; \text{Garanties } (G)$$

$$\text{Garanties } (G) \;\wedge\; \text{Conventions \& Autorité du Monde } (W_{\text{auth}}) \;\vdash\; \text{Responsabilités } (R) \;\leadsto\; \text{Finalités } (P)$$

Cette double implication rend immédiatement localisables deux classes majeures de défaillances invisibles dans le code seul :
- **La faille d'implémentation ou de preuve** (première ligne) : $M$ ne satisfait pas $G$, ou $E$ ne teste $M$ que sous une hypothèse $A_{\text{test}}$ plus restrictive que la réalité opérationnelle $A_{\text{env}}$ (ex. test sur base unique locale alors que la garantie est formulée sans réserve d'infrastructure).
- **La faille représentationnelle ou de cadrage** (deuxième ligne) : $M$ satisfait parfaitement sa garantie technique $G$ (ex. calcul exact de la somme des dépenses enregistrées), mais $W_{\text{auth}}$ est défaillant ou incomplet (ex. aucune distinction entre dépense déclarée et paiement réel, ou absence de mécanisme de proposition de remboursement pourtant attendu au titre de la responsabilité $R$).

### 3.2 La chaîne de représentation (`InformationRepresentation`) comme épine dorsale

Plutôt que de relier directement un besoin abstrait à une table SQL, SRM suit la **vie d'une représentation** à travers quatre états épistémiques :
1. `WORLD_REFERENT` : l'entité, convention ou événement dans le monde humain (hors machine).
2. `ACQUISITION_ACT` : l'événement d'interface par lequel un acteur soumet une déclaration ou commande à la machine, sous un régime d'identification et d'habilitation donné.
3. `AUTHORITATIVE_STATE` : l'inscription interne désignée comme source unique de vérité par la conception du système (et ses invariants de conservation / versionnement).
4. `DERIVED_PROJECTION` : toute vue recalculée, dénormalisée, mise en cache ou transportée vers un lecteur, caractérisée par sa fonction de dérivation et son **contrat de fraîcheur / convergence** vis-à-vis de l'`AUTHORITATIVE_STATE`.

### 3.3 L'opérateur d'émergence architecturale (*Twin Peaks Loop*)

SRM résout la question ouverte de [conceptual-model.md](../context/conceptual-model.md) (*hiérarchie ou perspectives complémentaires ?*) par une structure **stratifiée non strictement hiérarchique** :
- Les strates `L0` à `L6` ordonnent la **distance téléologique** entre le monde humain (`L0`) et la matière exécutable (`L6`).
- Mais toute décision de conception (`DesignDecision` en `L5`) peut porter des arêtes montantes typées :
  - `introducesThreat` vers un `Threat` (nouveau mode de défaillance créé par l'architecture elle-même),
  - `inducesGuarantee` vers une `Guarantee` marquée `origin: ARCHITECTURAL_DERIVED` (propriété technique rendue indispensable par la conception choisie),
  - `constrainsGuarantee` vers une `Guarantee` métier `origin: DOMAIN_PRIMARY` (ajout d'une condition ou limite temporelle induite par l'asynchronisme ou le partitionnement).

### 3.4 La réification du négatif : Lacunes, Contradictions et Defeaters

Dans SRM, l'ignorance et la contradiction ne sont pas des erreurs de parsing à nettoyer avant publication : ce sont les **résultats scientifiques les plus précieux de l'analyse**. Le métamodèle oblige donc à représenter explicitement :
- les nœuds et relations au statut `UNKNOWN` ou `CONTRADICTED`,
- les **anomalies structurelles de confrontation** (responsabilité orpheline de garantie, garantie sans mécanisme, mécanisme orphelin de finalité, écart de périmètre entre garantie et preuve),
- les **Defeaters** attachés à une garantie ou à une preuve (scénarios limites, dettes techniques documentées, hypothèses implicites non gardées).
