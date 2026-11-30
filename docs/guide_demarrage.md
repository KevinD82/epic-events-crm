# Comprendre l'architecture du CRM (guide de soutenance)

## 1. Une commande, du clavier à PostgreSQL

Exemple : `python epicevents.py clients`.

1. `epicevents.py` reçoit la commande et ouvre une session de base de données.
2. `crm/auth.py` vérifie que la personne est connectée (jeton JWT).
3. `crm/services.py` vérifie que son département a le droit de consulter les clients.
4. `crm/permissions.py` définit les autorisations de chaque département.
5. `crm/repositories.py` exécute une requête SQLAlchemy vers PostgreSQL.
6. `crm/models.py` décrit les tables que SQLAlchemy manipule.
7. `epicevents.py` affiche la liste des clients.

**Ne pas confondre :** le *service* décide si une opération est autorisée ;
le *repository* sait comment récupérer les données ; le *modèle* décrit les tables.

## 2. Pourquoi garder les trois couches ?

- `models.py` : évite d'écrire les tables SQL dans toutes les fonctions.
- `repositories.py` : regroupe les requêtes SQLAlchemy.
- `services.py` : centralise les règles (ex. un commercial ne modifie que ses clients).

On pourrait tout regrouper, mais les droits seraient mélangés aux requêtes :
ce serait plus difficile à sécuriser et à expliquer.

## 3. Deux exemples de tests

```python
assert validate_id("3") == 3
```

Le test réussit si la valeur obtenue est 3.

```python
with pytest.raises(ValidationError):
    validate_id("abc")
```

Le test réussit si la fonction **refuse** `abc` avec l'erreur attendue.

## 4. Pourquoi conserve-t-on plusieurs tests ?

La matrice des permissions couvre toutes les actions et tous les départements.
Ce n'est pas un doublon : chaque combinaison peut ouvrir une faille.
En revanche, certaines variations de saisie (plusieurs formats incorrects
similaires) ont été réduites pour conserver une suite plus lisible.

## 5. Étape 6 — ce qu'il faut pouvoir expliquer

- Les mots de passe sont *hachés* avec Argon2 : on ne conserve pas le mot de passe lisible.
- Le JWT représente la session ; sa signature et son expiration sont vérifiées.
- Le JWT est lié au hachage actuel : un changement de mot de passe invalide l'ancien jeton.
- La gestion peut réinitialiser le mot de passe d'un autre salarié. Le salarié doit le changer avant de continuer.
- Les données fournies au clavier sont validées avant d'être enregistrées.
- Les requêtes SQLAlchemy sont paramétrées : on ne concatène pas les saisies dans du SQL brut.

## 6. Commandes utiles

```powershell
python epicevents.py
pytest -q
pytest --cov=crm --cov-report=term-missing
```

Les tests d'intégration nécessitent une **base de test PostgreSQL distincte**.
Ne jamais faire tourner les tests sur la vraie base.

## 7. Pour l'étape 7

On garde la séparation existante. Ajouter les filtres au bon endroit :
les requêtes dans `repositories.py`, les autorisations dans `services.py`
et l'affichage des options dans `epicevents.py`.
