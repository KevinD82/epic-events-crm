# Epic Events CRM — Projet 12

Application CRM interne en **ligne de commande** avec Python, SQLAlchemy, PostgreSQL,
authentification JWT, hachage Argon2 et permissions par département.

## Comment s'y retrouver ?

| Fichier | Rôle |
| --- | --- |
| `epicevents.py` | Commandes saisies par l'utilisateur et affichage des réponses |
| `crm/services.py` | Règles métier et contrôles d'accès aux opérations |
| `crm/repositories.py` | Requêtes de lecture/écriture SQLAlchemy |
| `crm/models.py` | Tables et relations de la base de données |
| `crm/permissions.py` | Matrice des droits par département |
| `crm/auth.py` et `crm/security.py` | Authentification, jetons JWT et mots de passe |
| `crm/validators.py` et `crm/prompts.py` | Validation et saisie au clavier |
| `tests/unitaires/`, `tests/integration/` | Tests automatisés séparés par objectif |

## Installation

Cette version utilise **Python 3.14 ou supérieur** pour afficher `*` pendant la saisie des mots de passe (`getpass(echo_char="*")`). Cela satisfait l'exigence du sujet « Python 3.9 ou supérieur », mais la version présente n'est pas compatible telle quelle avec Python 3.9–3.13.

1. Installer PostgreSQL et créer un utilisateur applicatif non privilégié et deux bases distinctes, par exemple `epicevents` et `epicevents_test`.
2. Créer un environnement virtuel : `python -m venv env` puis l'activer.
3. Installer les dépendances : `pip install -r requirements.txt` (seulement 7 dépendances directes sont listées ; pip installe le reste automatiquement).
4. Copier `.env.example` en `.env`, puis compléter les paramètres PostgreSQL et une longue clé JWT générée aléatoirement.
5. Initialiser les tables : `python init_db.py`.
6. Créer le premier gestionnaire avec `python create_manager.py`, puis lancer `python epicevents.py` pour afficher les commandes.

**Sécurité :** ne jamais committer `.env`, les fichiers `.backup`, les jetons ou les données personnelles. Ne pas utiliser `seed_demo.py` sur une base réelle.

### Mise à jour d'une installation existante

La colonne `employee.must_change_password` est utilisée par l'étape 6.A.7. Elle est créée automatiquement sur une **nouvelle** base via `init_db.py`. Sur une base **existante**, `create_all()` ne suffit pas.

- Faire et vérifier une sauvegarde PostgreSQL avant la modification.
- Exécuter `migrations/001_must_change_password.sql` **sur la base `epicevents` existante**, depuis un client PostgreSQL / pgAdmin, ou via SQLAlchemy.
- Vérifier que la colonne `must_change_password` existe et que les collaborateurs existants ont la valeur `FALSE`.
- Ne pas réinitialiser ou supprimer la base de production pour appliquer cette migration.

## Fonctionnement des mots de passe

Un collaborateur connecté peut lancer :

```text
python epicevents.py change-password
```

Un gestionnaire autorisé affiche les numéros internes avec :

```text
python epicevents.py employees
```

Il peut ensuite réinitialiser un mot de passe à partir de l'**ID numérique de base** affiché avant le nom :

```text
python epicevents.py reset-password 6
```

`6` est un **exemple d'ID SQL**, à ne pas confondre avec le numéro RH `S002`. Le mot de passe provisoire est affiché une seule fois. Il doit être transmis au salarié par un canal sécurisé et ne doit pas être copié dans un journal ou une capture d'écran. Le compte se connecte alors avec ce mot de passe, puis doit exécuter `change-password`. Toutes les autres commandes protégées sont refusées jusqu'au changement. Les jetons JWT établis avec l'ancien mot de passe ne sont plus acceptés.

La fonctionnalité « mot de passe oublié » est un **complément optionnel** au sujet : elle est terminée pour permettre de passer à l'étape 7, mais n'est pas indispensable au cahier des charges.

## Tests

```powershell
pytest -q
pytest --cov=crm --cov-report=term-missing
```

Les tests d'intégration utilisent la base `TEST_DB_NAME`. **Cette base de test est vidée/recréée** par les fixtures : ne jamais donner à `TEST_DB_NAME` le nom d'une base contenant des données à conserver. Vérifier les noms dans `.env` avant `pytest`.

Pour alléger la suite, les tests unitaires de saisie conservent des cas représentatifs
(plutôt que toutes les variantes équivalentes). La matrice complète des permissions
reste vérifiée. **Ne supprimez pas des tests uniquement pour faire baisser leur nombre.**

## Étapes suivantes du sujet

- **Étape 7 :** ergonomie du terminal (Click / Rich facultatifs), filtres des contrats et événements, traitement des saisies et de `Ctrl+C`.
- **Étape 8 :** intégration de Sentry pour erreurs inattendues, créations/modifications de collaborateurs, et signatures de contrats.
- **Étape 9 :** documentation finale, schéma SQL, vérification des secrets, publication GitHub et soutenance.

Voir `docs/etape_6_bilan.md` pour les fonctionnalités et points de vérification de l'étape 6.
