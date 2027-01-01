# AI-powered Solution Representation

## Problématique

L'intelligence artificielle permet de déléguer une part croissante de la conception et de l'implémentation des logiciels.

Cependant, la capacité à produire du code ne garantit pas la capacité humaine à comprendre, maîtriser, contrôler et faire évoluer les systèmes ainsi produits.

La maîtrise d'un système ne doit pas dépendre exclusivement de la connaissance de son code source.

## Objectif

Construire une représentation explicite, structurée, navigable et vérifiable d'une solution informatique, depuis sa raison d'être dans le monde humain jusqu'à son implémentation technique.

Cette représentation doit permettre de répondre aux questions suivantes :

- Dans quelle partie du monde cette solution intervient-elle ?
- Pourquoi existe-t-elle ?
- Quelles données et représentations lui confie-t-on ?
- Quelles responsabilités assume-t-elle ?
- Quelles garanties apporte-t-elle ?
- Quelles capacités mobilise-t-elle ?
- Comment ces capacités sont-elles implémentées ?
- Quelles preuves permettent d'établir la satisfaction des garanties ?
- Quelles sont ses limites, ses lacunes et ses hypothèses ?
- Que risque-t-on de remettre en cause en la modifiant ?

## Principes fondateurs

Un système informatique ne manipule pas directement les objets du monde réel, mais des représentations de ces objets.

Une partie importante de son activité consiste à maintenir la fidélité de ces représentations au monde, à identifier les acteurs et à contrôler leurs droits.

Une responsabilité exprime ce dont le système doit rendre compte.

Une garantie exprime une propriété attendue et susceptible d'être vérifiée.

Une capacité exprime un moyen d'action du système.

Une implémentation constitue une réalisation concrète de ces moyens.

Une preuve apporte un élément permettant d'évaluer la satisfaction effective d'une garantie.

## Ambition

Développer une méthodologie générique, un modèle de connaissance, une brigade d'agents d'analyse et un navigateur interactif.

À terme, cette représentation devra également être exploitable par des agents IA, notamment au travers d'interfaces MCP.

POCOMA constitue le premier terrain d'expérimentation, mais ne doit pas déterminer à lui seul la structure du modèle générique.