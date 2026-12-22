#!/usr/bin/env bash
# Charge la couche or du lakehouse DVF dans BigQuery (dataset « dvf », région UE).
# Prévu pour Cloud Shell, où bq et python3 sont déjà installés et authentifiés.
#   bash bigquery/charger.sh <id du projet GCP>
# Fonctionne dans le bac à sable BigQuery (sans facturation) : les chargements par lot sont gratuits.
# Dans le bac à sable, les tables expirent au bout de 60 jours : relancer le script les recrée.
set -euo pipefail

PROJET="${1:?Usage : bash bigquery/charger.sh <id du projet GCP>}"
SOURCE="${DVF_EXPORT:-https://mael8zinsou.github.io/dvf/data/prix_idf.json}"
DATASET="${PROJET}:dvf"
ICI="$(cd "$(dirname "$0")" && pwd)"
SORTIE="$(mktemp -d)"

echo "1/4  Export de la carte remis en tables (${SOURCE})"
PYTHONPATH="${ICI}/../src" python3 -m dvf.bigquery "${SOURCE}" "${SORTIE}"

echo "2/4  Dataset ${DATASET}"
bq --project_id="${PROJET}" show --dataset "${DATASET}" >/dev/null 2>&1 \
  || bq --project_id="${PROJET}" mk --dataset --location=EU \
       --description "Prix du m² en Île-de-France (DVF 2021-2025), couche or" "${DATASET}"

echo "3/4  Chargement des tables"
# prix_commune : partitionnée par année (plage entière), regroupée par département et type de bien.
bq --project_id="${PROJET}" load --replace --source_format=NEWLINE_DELIMITED_JSON \
  --range_partitioning=annee,2021,2031,1 --clustering_fields=code_departement,type_local \
  "${DATASET}.prix_commune" "${SORTIE}/prix_commune.ndjson" "${ICI}/schemas/prix_commune.json"
bq --project_id="${PROJET}" load --replace --source_format=NEWLINE_DELIMITED_JSON \
  "${DATASET}.evolution" "${SORTIE}/evolution.ndjson" "${ICI}/schemas/evolution.json"
bq --project_id="${PROJET}" load --replace --source_format=CSV --skip_leading_rows=1 \
  "${DATASET}.communes" "${ICI}/centroides_idf.csv" "${ICI}/schemas/communes.json"

echo "4/4  Vues pour Looker Studio"
sed "s/{projet}/${PROJET}/g" "${ICI}/vues.sql" | bq --project_id="${PROJET}" query --use_legacy_sql=false

bq --project_id="${PROJET}" query --use_legacy_sql=false --format=pretty \
  "SELECT type_local, COUNT(*) AS lignes, COUNTIF(fiabilite = 'solide') AS solides
   FROM \`${PROJET}.dvf.prix_commune\` WHERE annee = 2025 GROUP BY type_local"
echo "Terminé. Requêtes d'exemple : bigquery/requetes.sql"
