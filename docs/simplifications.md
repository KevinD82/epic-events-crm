# Révision de simplification après l'étape 6

## Objectif

Alléger les points répétitifs sans sacrifier les fonctionnalités déjà validées ni les règles de sécurité.
L'architecture reste **explicite** pour un développeur débutant : modèles, accès à la base,
services métier, commandes du terminal. L'étape 7 n'est pas encore commencée.

## Changements effectués

1. `crm/services.py` : validation avant écriture conservée, mais code répétitif simplifié
   dans `update_employee` et `update_event` ; la fonction `change_password` est rendue plus directe.
   Le fichier passe d'environ 850 à 823 lignes.
2. `tests/unitaires/test_validators.py` : réduction de 13 variantes d'entrées de même famille
   (mauvais emails, numéros invalides, téléphones et formats de dates redondants).
   Les vérifications de limites et toutes les règles distinctes restent présentes.
3. `tests/integration/test_services.py` : trois cas représentatifs de lecture en intégration,
   plutôt que les neuf combinaisons de département × lecture. Ces neuf droits continuent
   à être vérifiés séparément dans `tests/unitaires/test_permissions.py`.
4. `requirements.txt` : sept dépendances directes, au lieu de lister également
   les sous-dépendances installées automatiquement par pip.
5. `docs/guide_debutant.md` : explication de la circulation d'une commande,
   de l'authentification, des autorisations et du rôle de chaque fichier.

## Ce qui est volontairement conservé

- Authentification JWT et stockage des mots de passe avec Argon2.
- Réinitialisation et changement obligatoires du mot de passe (étape 6).
- Accès SQLAlchemy et validations métier.
- Matrice des permissions complète et cas de sécurité sensibles.
- Toutes les commandes disponibles dans la version précédente.

## Vérifications

- Compilation Python : réussie.
- Environnement de vérification temporaire SQLite : **309 tests réussis, 5 échecs**.
  Ces échecs concernent le comportement des dates avec SQLite et des tests
  spécifiques à la configuration PostgreSQL ; ils ne démontrent pas une régression
  du code modifié, mais ne remplacent **pas** une vérification PostgreSQL.
- Résultat attendu à vérifier sur la machine du projet : **314 tests**.

## Installation et validation

1. Conserver la version précédente et la sauvegarde PostgreSQL.
2. Décompresser dans un autre dossier, ne pas remplacer `.env`, `.git` ou `sauvegardes/`.
3. Activer l'environnement virtuel Python puis `pip install -r requirements.txt`.
4. Vérifier que `DB_NAME` et `TEST_DB_NAME` sont différents.
5. Exécuter `pytest -q`, puis tester manuellement les commandes importantes.
6. Ne fusionner avec le dépôt Git qu'après vérification.

Cette révision est **ciblée et prudente** : elle ne divise pas par deux le projet.
Des suppressions plus importantes demanderaient une décision fonctionnelle sur les
commandes optionnelles à retirer. Il ne serait pas sûr de les supprimer au hasard.
