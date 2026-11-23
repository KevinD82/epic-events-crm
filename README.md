# Epic Events CRM — Projet 12

Application CRM interne développée en Python et PostgreSQL, utilisable en ligne de commande.

Elle permet aux collaborateurs d'Epic Events de consulter et gérer les clients, les contrats et les événements, avec des droits différents selon leur département.

## 1. Technologies utilisées

- **Python 3.14** : développement de l'application.
- **PostgreSQL** : stockage des données.
- **SQLAlchemy** : modèles et accès à la base de données.
- **Argon2** : hachage sécurisé des mots de passe.
- **PyJWT** : authentification persistante.
- **Rich** : affichage des données sous forme de tableaux.
- **Sentry** : journalisation des erreurs et des opérations importantes.
- **pytest** : tests unitaires et d'intégration.

L'application n'utilise pas de framework web : elle fonctionne directement dans un terminal.

## 2. Organisation du projet

| Fichier | Rôle |
|---|---|
| `epicevents.py` | Interface utilisateur et commandes |
| `crm/models.py` | Modèles SQLAlchemy et relations |
| `crm/repositories.py` | Accès aux données PostgreSQL |
| `crm/services.py` | Règles métier et permissions |
| `crm/permissions.py` | Droits des départements |
| `crm/auth.py` | Connexion et gestion des JWT |
| `crm/security.py` | Sécurité des mots de passe |
| `crm/validators.py` | Validation des données |
| `crm/prompts.py` | Saisie des informations |
| `init_db.py` | Initialisation des tables |
| `create_manager.py` | Création du premier gestionnaire |
| `tests/` | Tests automatisés |

Cette organisation sépare l'interface, la logique métier et l'accès aux données.

## 3. Installation

### Prérequis

- Python 3.14
- PostgreSQL
- Un terminal PowerShell ou équivalent

La version actuelle utilise `getpass(echo_char="*")` pour masquer les mots de passe. Cette fonctionnalité nécessite Python 3.14.

### Préparer PostgreSQL

Créer un utilisateur applicatif non privilégié et deux bases distinctes :

- `epicevents` : base principale.
- `epicevents_test` : base réservée aux tests.

Le compte applicatif doit disposer des droits nécessaires sur ces bases, sans utiliser le superutilisateur PostgreSQL.

**Attention : les tests d'intégration peuvent réinitialiser la base de test. Ne jamais utiliser la base principale comme base de test.**

### Créer l'environnement virtuel

Sous Windows PowerShell :

```powershell
python -m venv env
.\env\Scripts\Activate.ps1
```

### Installer les dépendances

```powershell
pip install -r requirements.txt
```

### Configurer les variables d'environnement

Copier `.env.example` dans un nouveau fichier `.env` :

```powershell
Copy-Item .env.example .env
```

Renseigner les paramètres de connexion PostgreSQL et la clé JWT.

Pour générer une clé JWT :

```powershell
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

La configuration comprend notamment :

- `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME`
- `TEST_DB_NAME`
- `JWT_SECRET_KEY`
- `JWT_EXPIRATION_MINUTES`
- `SENTRY_DSN` (facultatif pour une utilisation locale sans Sentry)

Ne jamais publier `.env` sur GitHub.

### Initialiser le CRM

```powershell
python init_db.py
```

Cette commande crée les tables, les trois départements et le compte technique destiné aux clients à réattribuer.

Créer ensuite le premier gestionnaire :

```powershell
python create_manager.py
```

Pour une base PostgreSQL existante ne possédant pas la colonne `must_change_password`, consulter `migrations/001_must_change_password.sql` et effectuer une sauvegarde avant toute migration.

## 4. Utilisation du CRM

Afficher les commandes disponibles :

```powershell
python epicevents.py
```

### Authentification

```powershell
python epicevents.py login
python epicevents.py whoami
python epicevents.py logout
python epicevents.py change-password
```

Un gestionnaire peut également réinitialiser le mot de passe d'un collaborateur :

```powershell
python epicevents.py reset-password 2
```

L'identifiant `2` est un exemple. Le collaborateur devra changer le mot de passe temporaire à sa prochaine connexion.

### Consultation des données

```powershell
python epicevents.py clients
python epicevents.py contracts
python epicevents.py events
python epicevents.py employees
```

La liste des employés est réservée à la gestion.

### Filtres des contrats

```powershell
python epicevents.py contracts --unsigned
python epicevents.py contracts --unpaid
```

- `--unsigned` : contrats non signés.
- `--unpaid` : contrats dont le paiement n'est pas terminé.

### Filtres des événements

```powershell
python epicevents.py events --unassigned
python epicevents.py events --mine
```

- `--unassigned` : événements sans support, accessible à la gestion.
- `--mine` : événements attribués au collaborateur du support connecté.

### Gestion des collaborateurs

Commandes réservées au département gestion :

```powershell
python epicevents.py create-employee
python epicevents.py update-employee 2
python epicevents.py delete-employee 2
```

Lorsqu'un commercial est supprimé, ses clients sont conservés et rattachés au compte technique `C000`, en attente de réattribution.

### Gestion des clients

```powershell
python epicevents.py create-client
python epicevents.py update-client 1
python epicevents.py reassign-client 1
```

Les droits dépendent du département connecté.

### Gestion des contrats

```powershell
python epicevents.py create-contract
python epicevents.py update-contract 1
```

La gestion peut créer et modifier les contrats. Un commercial peut modifier les contrats de ses propres clients, dans les limites de ses permissions.

### Gestion des événements

```powershell
python epicevents.py create-event
python epicevents.py assign-support 1
python epicevents.py update-event 1
```

La création d'un événement nécessite un contrat signé. La gestion affecte le support ; le collaborateur du support peut modifier les événements qui lui sont confiés.

**Les identifiants utilisés dans les exemples sont fictifs. Les commandes de création, modification et suppression agissent sur la base de données.**

## 5. Sécurité

L'application applique plusieurs mécanismes :

- Hachage des mots de passe avec Argon2.
- Authentification persistante avec JWT et expiration des sessions.
- Invalidation des anciens jetons après un changement de mot de passe.
- Permissions selon les départements gestion, commercial et support.
- Contrôles d'accès avant les opérations sensibles.
- Validation des données avant l'écriture en base.
- Requêtes SQL construites avec SQLAlchemy.
- Protection des paramètres sensibles dans un fichier `.env` ignoré par Git.

Le principe du moindre privilège limite les actions aux collaborateurs autorisés.

## 6. Journalisation avec Sentry

Sentry est utilisé pour enregistrer :

- Les exceptions inattendues.
- La création d'un collaborateur.
- La modification d'un collaborateur.
- La signature d'un contrat.

Les journaux métier transmettent des identifiants techniques plutôt que les informations personnelles des collaborateurs.

La configuration utilise la variable `SENTRY_DSN` dans `.env`.

Il convient de contrôler les informations techniques transmises dans les traces d'exception et de ne jamais journaliser volontairement des mots de passe ou des jetons JWT.

## 7. Tests automatisés

L'application possède des tests unitaires et des tests d'intégration.

Pour les exécuter :

```powershell
pytest -q
```

Pour mesurer la couverture du paquet `crm` :

```powershell
pytest --cov=crm --cov-report=term-missing
```

**Dernière vérification locale : 325 tests réussis le 23 novembre 2026.**

Les tests d'intégration utilisent la base configurée par `TEST_DB_NAME`, qui doit rester distincte de toute base contenant des données à conserver.

## 8. Schéma de la base de données

Le schéma relationnel est documenté dans :

`docs/schema_bdd.md`

Il présente les cinq entités principales :

- Département
- Collaborateur
- Client
- Contrat
- Événement

Il décrit les clés primaires, les clés étrangères et les principales relations entre les tables.

## 9. Documentation complémentaire

- `docs/schema_bdd.md` : schéma relationnel.
- `docs/guide_debutant.md` : explication de l'architecture.
- `docs/demo_requetes.sql` : exemples de requêtes SQL.
- `docs/etape_6_bilan.md` : bilan des fonctionnalités développées.
- `migrations/001_must_change_password.sql` : migration d'une base existante.

## 10. Livraison

Le projet est destiné à être publié sur GitHub avec son code source, sa documentation et ses tests.

Le fichier `.gitignore` exclut notamment les secrets locaux, les environnements virtuels, les sauvegardes PostgreSQL et les fichiers temporaires.

Avant toute publication, vérifier également qu'aucune information sensible n'est présente dans l'historique Git.
