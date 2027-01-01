# Règles permanentes du projet

## Rigueur épistémique

Ne jamais confondre :

- Une intention exprimée.
- Une exigence spécifiée.
- Une propriété déduite du code.
- Une propriété effectivement vérifiée.
- Une propriété observée en production.

Ne jamais présenter une garantie comme satisfaite uniquement parce qu'une implémentation semble destinée à la satisfaire.

Toute affirmation importante doit être accompagnée de sa provenance et de son statut.

## Statuts de connaissance

Distinguer au minimum :

- DECLARED : explicitement déclaré dans une source.
- INFERRED : déduit à partir des sources.
- HYPOTHETICAL : hypothèse à examiner.
- UNKNOWN : information indisponible.
- CONTRADICTED : affirmation contredite par une source.

La satisfaction d'une garantie doit faire l'objet d'une évaluation distincte : non évaluée, étayée partiellement, vérifiée dans un périmètre défini ou réfutée.

## Méthodologie

Partir du monde extérieur et des finalités, pas de l'inventaire des technologies.

Confronter systématiquement l'analyse descendante des intentions à l'analyse ascendante de l'implémentation.

Identifier les responsabilités sans garanties explicites, les garanties sans moyens identifiés, les mécanismes sans justification et les propriétés sans preuves suffisantes.

Rechercher activement les contre-exemples.

Distinguer les règles métier des mécanismes de représentation, de synchronisation, d'identification et d'autorisation.

## Traçabilité

Référencer les fichiers, symboles, lignes et révisions Git lorsque cela est possible.

Attribuer des identifiants stables aux éléments du modèle.

Ne pas inventer de spécifications absentes.

## Autonomie

Conserver les résultats intermédiaires dans des fichiers persistants.

Maintenir un journal des décisions, des questions ouvertes et de la progression.

Reprendre les travaux à partir de ces fichiers plutôt que recommencer l'analyse.

Ne pas modifier le code source des applications étudiées sans autorisation explicite.

Ne pas interrompre le travail pour une question secondaire pouvant être traitée par une hypothèse documentée.

Soumettre les décisions conceptuelles structurantes à validation humaine.