# DVF Lakehouse Île-de-France

Combien coûte le m² dans chaque commune d'Île-de-France (et chaque arrondissement
de Paris), pour un appartement ou une maison, et combien de m² on achète avec
300 000 € ? Le projet répond à partir des **Demandes de valeurs foncières (DVF)**
publiées par la DGFiP, avec un lakehouse Databricks en trois couches.

> Carte publiée : [en français](https://mael8zinsou.github.io/dvf/) · [in English](https://mael8zinsou.github.io/en/dvf/)

## Architecture

```
data.gouv.fr (DVF géolocalisées, 2021-2025, 8 départements)
   │  workflow GitHub (la Free Edition ne joint pas data.gouv.fr)
   ▼
Volume Unity Catalog  /Volumes/workspace/dvf/brut/{année}/{dép}.csv.gz
   │  bronze : fichiers tels quels, typés, provenance (_fichier, _ingere_le)
   ▼
argent_ventes : une ligne par vente d'un logement unique, nettoyée
   │  or : médianes par commune, type de bien et année
   ▼
or_prix_commune, or_evolution  ──►  export/prix_idf.json  ──►  carte
```

Le tout est décrit en **Databricks Asset Bundle** (`databricks.yml`) et déployé
par GitHub Actions. La CI lance les tests PySpark à chaque modification.

## Ce qu'il a fallu corriger dans les données

Mesuré sur les 2,4 millions de lignes IDF 2021-2025 (998 000 mutations) :

| Piège | Ampleur | Règle |
|---|---|---|
| Une vente s'étale sur plusieurs lignes (appartement + cave + parking), le prix est répété sur chacune | 2,4 lignes par mutation en moyenne | regroupement par `id_mutation` avant tout calcul |
| Ventes de plusieurs logements pour un prix global | 28 400 mutations | écartées : le prix au m² d'un lot n'est pas calculable |
| Prix symboliques, cessions entre proches | 1 % des appartements sous 396 €/m² | bornes 300 à 40 000 €/m², puis facteur 3 autour de la médiane de la commune |
| Neuf (VEFA) mêlé à l'ancien | 45 000 ventes | compté à part, médianes calculées sur l'ancien |
| Échanges, adjudications, expropriations | 7 300 mutations | seules les ventes sont gardées |
| Locaux commerciaux vendus avec un logement | | mutation écartée |

Après nettoyage : 670 000 ventes dans l'ancien, 45 000 dans le neuf.

## Fiabilité affichée

Une médiane n'a de sens qu'avec assez de ventes : **solide** à partir de 50 ventes,
**indicative** de 20 à 49, **insuffisante** en dessous (affichée grisée sur la carte).
L'évolution 2021-2025 n'est calculée que si les deux années sont au moins indicatives.

## Lancer les tests

```bash
pip install -e ".[dev]"   # Java 17+ requis pour PySpark
ruff check . && pytest -q
```

## Déployer sur Databricks (Free Edition)

1. Créer la variable `DATABRICKS_HOST` et le secret `DATABRICKS_TOKEN` du dépôt (Actions).
2. Lancer le workflow « Ingestion et calcul » : il télécharge les DVF, les dépose
   dans le volume, déploie le bundle, lance le job bronze, argent, or, puis publie
   l'export JSON sur la carte du portfolio si les chiffres ont changé
   (secret `PORTFOLIO_TOKEN` : jeton à grain fin limité au dépôt du portfolio, Contents en écriture).

Pourquoi l'ingestion passe par GitHub : dans la Free Edition, l'accès internet sortant
est limité à des domaines de confiance. Testé le 17/12/2026 : github.com et pypi.org
répondent, data.gouv.fr non (résolution DNS refusée).

## La couche or dans BigQuery

La même couche or est aussi chargée dans **BigQuery** (dataset `dvf`, région UE), pour être
interrogée en SQL et branchée sur Looker Studio. La source est l'export publié de la carte :
il contient toute la couche or et aucune adresse, donc rien de sensible ne quitte Databricks.

| Table ou vue | Contenu | Optimisation |
|---|---|---|
| `prix_commune` | médiane, quartiles, volumes par commune, type de bien et année | partitionnée par `annee` (plage entière), regroupée par `code_departement`, `type_local` |
| `evolution` | évolution 2021-2025 quand les deux années sont fiables | |
| `communes` | centre de chaque commune et arrondissement (latitude, longitude) | |
| `v_carte`, `v_evolution` | jointures prêtes pour Looker Studio (champ `lat_long`), rang dans le département | vues |

```bash
# Dans Cloud Shell, avec un projet GCP (le bac à sable BigQuery sans facturation suffit)
git clone https://github.com/Mael8zinsou/dvf-lakehouse-idf && cd dvf-lakehouse-idf
bash bigquery/charger.sh <id du projet>
```

Requêtes d'exemple (fenêtres, `QUALIFY`, élagage de partitions) : [`bigquery/requetes.sql`](bigquery/requetes.sql).
Centres des communes calculés depuis les contours de [france-geojson](https://github.com/gregoiredavid/france-geojson)
et, pour les arrondissements, de [click_that_hood](https://github.com/codeforgermany/click_that_hood).

## Source et licence des données

DVF géolocalisées, DGFiP et Etalab, [data.gouv.fr](https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres-geolocalisees/),
Licence Ouverte 2.0. Les DVF ne couvrent pas l'Alsace, la Moselle ni Mayotte, sans effet ici.
