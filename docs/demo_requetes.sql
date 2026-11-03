-- =============================================================
-- Requêtes de démonstration — Epic Events CRM
-- À ouvrir dans pgAdmin (base epicevents > Query Tool > Open File)
-- Sélectionner une requête puis F5 pour n'exécuter qu'elle.
-- =============================================================

-- 1. Les départements (insérés par init_db.py)
SELECT * FROM department;

-- 2. Les collaborateurs avec leur département
--    Montre que password_hash contient un hash Argon2, jamais le mot de passe.
SELECT e.id,
       e.employee_number,
       e.full_name,
       e.email,
       d.name AS department,
       e.password_hash
FROM employee AS e
JOIN department AS d ON d.id = e.department_id;

-- 3. Même mot de passe, hashs différents : effet du sel.
SELECT employee_number, full_name, password_hash
FROM employee
ORDER BY employee_number;