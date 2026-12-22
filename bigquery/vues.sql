-- Vues lues par le tableau de bord Looker Studio. {projet} est remplacé par charger.sh.

-- Une ligne par commune, type de bien et année, avec un point « lat,long » que Looker Studio
-- reconnaît comme coordonnées géographiques.
CREATE OR REPLACE VIEW `{projet}.dvf.v_carte` AS
SELECT
  p.*,
  c.latitude,
  c.longitude,
  FORMAT('%.5f,%.5f', c.latitude, c.longitude) AS lat_long,
  p.fiabilite != 'insuffisante' AS affichable
FROM `{projet}.dvf.prix_commune` AS p
JOIN `{projet}.dvf.communes` AS c USING (code_commune);

-- Évolution 2021-2025 avec le rang de la commune dans son département.
CREATE OR REPLACE VIEW `{projet}.dvf.v_evolution` AS
SELECT
  e.*,
  c.latitude,
  c.longitude,
  FORMAT('%.5f,%.5f', c.latitude, c.longitude) AS lat_long,
  RANK() OVER (PARTITION BY e.code_departement, e.type_local ORDER BY e.evolution_pct DESC) AS rang_hausse_dep
FROM `{projet}.dvf.evolution` AS e
JOIN `{projet}.dvf.communes` AS c USING (code_commune);
