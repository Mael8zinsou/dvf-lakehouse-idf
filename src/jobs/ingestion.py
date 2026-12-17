"""Télécharge les fichiers DVF IDF dans le volume Unity Catalog (idempotent).

Si l'accès internet sortant est refusé (Free Edition), le workflow GitHub
.github/workflows/ingestion.yml dépose les mêmes fichiers à la place.
"""

import os
import shutil
import urllib.request

from pyspark.sql import SparkSession

from dvf import config as C
from dvf.taches import parametres, volume

a = parametres("forcer")
spark = SparkSession.builder.getOrCreate()
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {a.catalogue}.{a.schema}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {a.catalogue}.{a.schema}.brut")

for annee in C.ANNEES:
    for dep in C.DEPARTEMENTS_IDF:
        cible = f"{volume(a)}/{annee}/{dep}.csv.gz"
        if os.path.exists(cible) and not a.forcer:
            continue
        os.makedirs(os.path.dirname(cible), exist_ok=True)
        with urllib.request.urlopen(C.URL_DVF.format(annee=annee, dep=dep), timeout=120) as r, open(cible, "wb") as f:
            shutil.copyfileobj(r, f)
        print("ok", cible)
