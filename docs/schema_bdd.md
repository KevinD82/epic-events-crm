# Schéma de la base de données — Epic Events CRM

```mermaid
%%{init: {"themeVariables": {"fontFamily": "Arial"}}}%%
erDiagram
    DEPARTMENT ||--o{ EMPLOYEE : "regroupe"
    EMPLOYEE ||--o{ CLIENT : "est le commercial de"
    CLIENT ||--o{ CONTRACT : "possède"
    CONTRACT ||--o| EVENT : "donne lieu à"
    EMPLOYEE |o--o{ EVENT : "est le support de"

    DEPARTMENT {
        int id PK
        string name UK "gestion / commercial / support"
    }

    EMPLOYEE {
        int id PK
        string employee_number UK
        string full_name
        string email UK
        string password_hash "haché avec argon2"
        boolean must_change_password "changement obligatoire après réinitialisation"
        int department_id FK
    }

    CLIENT {
        int id PK
        string full_name
        string email UK
        string phone
        string company_name
        datetime created_at "premier contact"
        datetime updated_at "dernière mise à jour"
        int sales_contact_id FK "commercial responsable"
    }

    CONTRACT {
        int id PK
        int client_id FK
        decimal total_amount
        decimal remaining_amount
        datetime created_at
        boolean is_signed
    }

    EVENT {
        int id PK
        string name
        int contract_id FK, UK "un seul événement par contrat"
        int support_contact_id FK "peut être vide"
        datetime start_date
        datetime end_date
        string location
        int attendees
        text notes
    }
```