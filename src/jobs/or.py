import json
import os

from pyspark.sql import SparkSession

from dvf import config as C
from dvf import export, gold
from dvf.taches import parametres, table, volume

a = parametres()
spark = SparkSession.builder.getOrCreate()
prix = gold.prix_commune(spark.table(table(a, "argent_ventes")))
prix.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(table(a, "or_prix_commune"))
evol = gold.evolution(spark.table(table(a, "or_prix_commune")))
evol.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(table(a, "or_evolution"))

donnees = export.construire(
    [r.asDict() for r in spark.table(table(a, "or_prix_commune")).collect()],
    [r.asDict() for r in spark.table(table(a, "or_evolution")).collect()],
    f"{min(C.ANNEES)}-{max(C.ANNEES)}",
)
os.makedirs(f"{volume(a)}/export", exist_ok=True)
export.ecrire(donnees, f"{volume(a)}/export/prix_idf.json")
print(json.dumps({"communes": len(donnees["communes"])}))
