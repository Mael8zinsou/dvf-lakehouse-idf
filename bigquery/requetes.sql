-- Requêtes d'exemple sur le dataset dvf (remplacer mon-projet par l'id du projet GCP).

-- 1. Les 10 communes (hors Paris) où le m² d'appartement est le plus cher en 2025, ventes solides seulement.
--    Le filtre sur annee ne lit qu'une partition, celui sur type_local profite du regroupement.
SELECT nom_commune, code_departement, prix_m2_median, n_ventes
FROM `mon-projet.dvf.prix_commune`
WHERE annee = 2025 AND type_local = 'Appartement' AND fiabilite = 'solide' AND code_departement != '75'
ORDER BY prix_m2_median DESC
LIMIT 10;

-- 2. Écart à la médiane du département : où le m² est-il le plus « abordable » par rapport à ses voisines ?
SELECT
  nom_commune,
  code_departement,
  prix_m2_median,
  PERCENTILE_CONT(prix_m2_median, 0.5) OVER (PARTITION BY code_departement) AS mediane_dep,
  ROUND(100 * (prix_m2_median / PERCENTILE_CONT(prix_m2_median, 0.5) OVER (PARTITION BY code_departement) - 1), 1)
    AS ecart_pct
FROM `mon-projet.dvf.prix_commune`
WHERE annee = 2025 AND type_local = 'Maison' AND fiabilite = 'solide'
QUALIFY ecart_pct < -25
ORDER BY ecart_pct;

-- 3. Trajectoire année par année d'un arrondissement, avec la variation sur un an.
SELECT
  annee,
  prix_m2_median,
  ROUND(100 * SAFE_DIVIDE(prix_m2_median - LAG(prix_m2_median) OVER w, LAG(prix_m2_median) OVER w), 1) AS variation_1an_pct
FROM `mon-projet.dvf.prix_commune`
WHERE code_commune = '75111' AND type_local = 'Appartement'
WINDOW w AS (ORDER BY annee)
ORDER BY annee;

-- 4. Combien de m² pour 300 000 € : la part des communes où l'on dépasse 60 m² en appartement, par département.
SELECT
  code_departement,
  COUNTIF(m2_pour_budget >= 60) AS communes_60m2_et_plus,
  COUNT(*) AS communes,
  ROUND(100 * COUNTIF(m2_pour_budget >= 60) / COUNT(*), 1) AS part_pct
FROM `mon-projet.dvf.prix_commune`
WHERE annee = 2025 AND type_local = 'Appartement' AND fiabilite != 'insuffisante'
GROUP BY code_departement
ORDER BY part_pct DESC;
