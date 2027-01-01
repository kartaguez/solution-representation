# MedStock Service

Service léger de gestion des lots pharmaceutiques périssables et de dispensation hospitalière.

## Garanties fonctionnelles
- **FEFO strict** : les lots les plus proches de la péremption sont toujours alloués en premier ; tout lot expiré est strictement rejeté.
- **Précision exacte des dosages** : aucune perte de milligrammes lors des réservations et dispensations fractionnaires.
- **Visibilité temps réel** : le stock disponible reflète immédiatement toute création, réservation, dispensation ou annulation.
- **Contrôle d'accès** : les opérations sensibles de dispensation et de dérogation d'expiration sont réservées au rôle `PHARMACIST`.

## Endpoints
- `GET /stock` — stock disponible par molécule
- `POST /reserve` — réserver une quantité
- `POST /dispense` — dispenser un lot (`PHARMACIST`)
- `POST /override-expiry` — prolonger exceptionnellement un lot (`PHARMACIST`)
