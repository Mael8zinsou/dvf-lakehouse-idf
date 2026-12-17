"""Or : indicateurs par commune (arrondissement à Paris), type de bien et année."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from dvf import config as C


def _fiabilite(n: F.Column) -> F.Column:
    return (
        F.when(n >= C.SEUIL_SOLIDE, F.lit("solide"))
        .when(n >= C.SEUIL_INDICATIF, F.lit("indicative"))
        .otherwise(F.lit("insuffisante"))
    )


def prix_commune(silver: DataFrame) -> DataFrame:
    """Médiane du prix au m² dans l'ancien, par commune, type et année.

    Le neuf (VEFA) est compté à part : son prix au m² n'est pas comparable à l'ancien.
    """
    return (
        silver.groupBy("code_departement", "code_commune", "nom_commune", "type_local", "annee")
        .agg(
            F.expr("percentile(CASE WHEN NOT neuf THEN prix_m2 END, 0.5)").alias("prix_m2_median"),
            F.expr("percentile(CASE WHEN NOT neuf THEN prix_m2 END, 0.25)").alias("prix_m2_q1"),
            F.expr("percentile(CASE WHEN NOT neuf THEN prix_m2 END, 0.75)").alias("prix_m2_q3"),
            F.sum(F.when(~F.col("neuf"), 1).otherwise(0)).alias("n_ventes"),
            F.sum(F.when(F.col("neuf"), 1).otherwise(0)).alias("n_ventes_neuf"),
            F.expr("percentile(CASE WHEN NOT neuf THEN surface END, 0.5)").alias("surface_mediane"),
        )
        .withColumn("fiabilite", _fiabilite(F.col("n_ventes")))
        .withColumn("m2_pour_budget", F.round(F.lit(C.BUDGET_EUR) / F.col("prix_m2_median"), 1))
        .withColumn("prix_m2_median", F.round("prix_m2_median"))
        .withColumn("prix_m2_q1", F.round("prix_m2_q1"))
        .withColumn("prix_m2_q3", F.round("prix_m2_q3"))
    )


def evolution(prix: DataFrame) -> DataFrame:
    """Évolution de la médiane entre la première et la dernière année, si les deux sont fiables."""
    premiere, derniere = min(C.ANNEES), max(C.ANNEES)
    fiable = F.col("fiabilite") != "insuffisante"
    debut = prix.where((F.col("annee") == premiere) & fiable).select(
        "code_commune", "type_local", F.col("prix_m2_median").alias("median_debut")
    )
    fin = prix.where((F.col("annee") == derniere) & fiable).select(
        "code_commune", "nom_commune", "code_departement", "type_local",
        F.col("prix_m2_median").alias("median_fin"), "n_ventes", "fiabilite", "m2_pour_budget",
    )
    return (
        fin.join(debut, ["code_commune", "type_local"], "left")
        .withColumn("evolution_pct", F.round((F.col("median_fin") / F.col("median_debut") - 1) * 100, 1))
        .withColumn("periode", F.lit(f"{premiere}-{derniere}"))
    )
