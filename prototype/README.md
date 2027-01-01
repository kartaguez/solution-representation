# Navigateur Expérimental SRM v1.2 (`prototype/`)

Prototype web interactif autonome permettant d'explorer toute représentation de solution conforme au schéma [solution-representation.schema.json](../model/schema/solution-representation.schema.json).

## Indépendance vis-à-vis des données

Aucune donnée métier ni aucun identifiant POCOMA n'est codé en dur dans `prototype/src/graphEngine.js` ni `prototype/src/app.js`. Le navigateur charge dynamiquement :
- par défaut : `../analyses/pocoma/model/pocoma-solution-model.json` ;
- via le sélecteur : le modèle témoin hors domaine `src/demoFixture.json` (`ClinicalRx Guard`) ;
- via le bouton **Importer JSON** : n'importe quel fichier JSON SRM v1.2 local.

## Lancement local

Depuis la racine du workspace `/Users/julien.guezennec/Dev/projects/solution-representation` :

```bash
python3 -m http.server 8765
```

Puis ouvrir dans un navigateur : `http://127.0.0.1:8765/prototype/`

## Tests automatisés du moteur de graphe et d'indépendance UI

```bash
node --test prototype/tests/graphEngine.test.mjs
```
