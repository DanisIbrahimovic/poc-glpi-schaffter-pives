-- 7.3 Catalogue de services (formulaires GLPI 12) et profil Self-Service
-- Équivalent dans l'interface :
--   Administration > Formulaires > « Signaler un incident » / « Demander un service » > questions
--     « Catégorie » et « Titre » : cocher « Obligatoire » ; question « Catégorie » : filtrer sur Incidents / Demandes
--   Administration > Profils > Self-Service > Outils : Réservations et FAQ décochés
-- Les questions sont identifiées par leur nom interne (formulaires par défaut, noms anglais en base).

-- Formulaire 1 « Report an issue » (incidents) / 2 « Request a service » (demandes)
UPDATE glpi_forms_questions q
JOIN glpi_forms_sections s ON s.id = q.forms_sections_id
SET q.is_mandatory = 1
WHERE s.forms_forms_id IN (1, 2) AND q.name IN ('Category', 'Title');

UPDATE glpi_forms_questions q
JOIN glpi_forms_sections s ON s.id = q.forms_sections_id
SET q.extra_data = JSON_SET(q.extra_data, '$.categories_filter', JSON_ARRAY('incident'))
WHERE s.forms_forms_id = 1 AND q.name = 'Category';

UPDATE glpi_forms_questions q
JOIN glpi_forms_sections s ON s.id = q.forms_sections_id
SET q.extra_data = JSON_SET(q.extra_data, '$.categories_filter', JSON_ARRAY('request'))
WHERE s.forms_forms_id = 2 AND q.name = 'Category';

-- Self-Service : uniquement la création et le suivi de ses tickets (pas de réservations ni de FAQ)
UPDATE glpi_profilerights SET rights = 0 WHERE profiles_id = 1 AND name IN ('reservation', 'knowbase');

SELECT s.forms_forms_id, q.name, q.is_mandatory, JSON_EXTRACT(q.extra_data, '$.categories_filter') filtre
FROM glpi_forms_questions q JOIN glpi_forms_sections s ON s.id = q.forms_sections_id
WHERE q.name IN ('Category', 'Title', 'Description') ORDER BY 1, 2;
SELECT name, rights FROM glpi_profilerights WHERE profiles_id = 1 AND name IN ('reservation', 'knowbase', 'ticket');
