# Étape 6 — Bilan et reprise à l'étape 7

## Fonctionnalités métier disponibles

| Domaine | Opérations | Droits importants |
| --- | --- | --- |
| Collaborateurs | Créer, modifier, supprimer | Gestion uniquement |
| Clients | Créer, modifier, réattribuer | Commercial propriétaire, réattribution par la gestion |
| Contrats | Créer, modifier et signer | Gestion ; commercial pour ses contrats |
| Événements | Créer, attribuer le support, modifier | Création commercial, attribution gestion, modification support propriétaire |
| Comptes | Connexion, déconnexion, changement de mot de passe | Collaborateur connecté |
| Récupération de compte | Réinitialisation et changement forcé | Gestion uniquement, pas de réinitialisation de soi-même ni de C000 |

Le mot de passe temporaire est généré avec `secrets`, haché avec Argon2 et remplacé par le salarié. Le contrôle du champ `must_change_password` se trouve dans `crm/auth.py`, appelé par chaque commande protégée. Les JWT contiennent une empreinte du hash du mot de passe pour invalider les sessions précédentes après réinitialisation.

## Pour l'évaluateur

- `epicevents.py` = interaction avec l'utilisateur ; `services.py` = règles métier ; `repositories.py` = accès SQL ; `models.py` = structure de la base.
- Les permissions sont définies dans `crm/permissions.py` et contrôlées par les services.
- La validation s'effectue avant l'écriture SQL ; SQLAlchemy construit les requêtes avec paramètres, sans concaténation de SQL fourni par l'utilisateur.
- `pytest.raises()` attend une exception ; `assert` valide une condition ; les fixtures préparent une base de test indépendante.
- Les tests de lecture/écriture avec SQLAlchemy sont des tests d'intégration ; ceux des validateurs/permissions sont unitaires.

## Vérifications avant d'ouvrir l'étape 7

1. Installer les dépendances avec Python 3.14+.
2. Vérifier que la colonne `must_change_password` a été migrée dans la base PostgreSQL existante (voir `migrations/001_must_change_password.sql`).
3. Exécuter `pytest -q` **sur la base de test** ; ne jamais lancer ces tests sur la base de démonstration ou de production.
4. Tester la réinitialisation sur un **compte de démonstration** : gestionnaire → `reset-password <id_SQL>` → connexion du salarié → commande `events` refusée → `change-password` autorisée → `events` autorisée.
5. Tester que le précédent mot de passe et les anciens JWT ne donnent plus accès à l'application.
6. Faire un commit Git local après vérification et avant l'étape 7.

## Ce qui reste à faire selon les documents pédagogiques

- Étape 7 : interface et filtres de lecture (mes événements / sans support / contrats impayés ou non signés).
- Étape 8 : Sentry.
- Étape 9 : dépôt GitHub, installation reproductible, présentation et schéma de base.

**Ne pas prétendre que l'étape 7 ou Sentry sont terminés : ce sont les prochaines étapes.**
