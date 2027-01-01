# Modèle conceptuel initial

Le modèle suivant constitue une hypothèse de travail, et non une ontologie définitive.

## Dimensions de représentation

### Niveau 0 — Monde extérieur

Acteurs humains, organisations, rôles, relations, objets, événements, conventions, règles et phénomènes indépendants du système informatique.

### Niveau 1 — Finalités

Besoins, problèmes, intentions, objectifs et valeur attendue de la solution.

### Niveau 2 — Responsabilités

Engagements du système vis-à-vis de ses utilisateurs et de son environnement.

Identifier notamment les données confiées au système, leur autorité, leur provenance et les obligations associées à leur conservation et à leur fidélité.

### Niveau 3 — Garanties

Propriétés fonctionnelles et non fonctionnelles attendues.

Invariants, intégrité, cohérence, sécurité, autorisation, disponibilité, performance, confidentialité et propriétés temporelles.

Chaque garantie doit préciser son périmètre, ses conditions et ses limites.

### Niveau 4 — Capacités

Opérations, actions et mécanismes permettant au système d'assumer ses responsabilités et de satisfaire ses garanties.

Les capacités peuvent être décomposées récursivement et mutualisées.

### Niveau 5 — Conception

Architecture logique, composants, modèles de données, protocoles, algorithmes, interactions et décisions de conception.

### Niveau 6 — Implémentation

Modules, classes, fonctions, configurations, dépendances, infrastructure et mécanismes d'exécution.

## Dimensions transversales

- Preuves et éléments de vérification.
- Hypothèses et conditions de validité.
- Risques et modes de défaillance.
- Décisions et alternatives.
- Provenance des connaissances.
- Incertitudes et contradictions.

## Relations

Étudier notamment les relations suivantes :

- represents
- motivates
- assumesResponsibilityFor
- requires
- guarantees
- decomposesInto
- contributesTo
- implements
- dependsOn
- verifies
- supports
- contradicts
- threatens

Le modèle doit permettre des relations plusieurs-à-plusieurs et des décompositions récursives.

Il ne doit pas imposer artificiellement une hiérarchie lorsque les relations observées relèvent d'un graphe.

## Question ouverte

Déterminer si ces niveaux constituent réellement une hiérarchie, des perspectives complémentaires ou une combinaison des deux.