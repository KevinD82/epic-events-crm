-- À exécuter une fois sur une base Epic Events existante, après sauvegarde.
-- PostgreSQL 18 / migration compatible avec les données déjà enregistrées.
ALTER TABLE employee
    ADD COLUMN IF NOT EXISTS must_change_password BOOLEAN NOT NULL DEFAULT FALSE;
