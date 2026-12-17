"""Argent : une ligne par vente d'un logement unique en Île-de-France, nettoyée.

Une mutation DVF s'étale sur plusieurs lignes (une par local et par parcelle), et
valeur_fonciere y est répétée : on regroupe donc par id_mutation avant tout calcul.
"""

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

from dvf import config as C


def mutations(bronze: DataFrame) -> DataFrame:
    """Résume chaque mutation IDF en une ligne."""
    logement = F.col("type_local").isin(*C.TYPES_LOGEMENT)
    # Un logement = un local distinct, même s'il apparaît sur plusieurs parcelles.
    cle_logement = F.when(
        logement,
        F.concat_ws(
            "|",
            "id_parcelle",
            "type_local",
            F.col("surface_reelle_bati").cast("string"),
            F.col("nombre_pieces_principales").cast("string"),
            "lot1_numero",
        ),
    )
    return (
        bronze.where(F.col("code_departement").isin(*C.DEPARTEMENTS_IDF))
        .groupBy("id_mutation")
        .agg(
            F.first("date_mutation").alias("date_mutation"),
            F.first("nature_mutation").alias("nature_mutation"),
            F.first("code_departement").alias("code_departement"),
            F.first("code_commune").alias("code_commune"),
            F.first("nom_commune").alias("nom_commune"),
            F.countDistinct("code_commune").alias("n_communes"),
            F.max("valeur_fonciere").alias("prix"),
            F.countDistinct("valeur_fonciere").alias("n_prix"),
            F.countDistinct(cle_logement).alias("n_logements"),
            F.sum(F.when(F.col("type_local") == "Local industriel. commercial ou assimilé", 1).otherwise(0)).alias(
                "n_locaux_activite"
            ),
            F.first(F.when(logement, F.col("type_local")), ignorenulls=True).alias("type_local"),
            F.max(F.when(logement, F.col("surface_reelle_bati"))).alias("surface"),
            F.max(F.when(logement, F.col("nombre_pieces_principales"))).alias("pieces"),
            F.first(F.when(logement, F.col("longitude")), ignorenulls=True).alias("longitude"),
            F.first(F.when(logement, F.col("latitude")), ignorenulls=True).alias("latitude"),
        )
    )


def ventes_simples(muts: DataFrame) -> DataFrame:
    """Garde les ventes d'un seul logement, sans local d'activité, sur une seule commune."""
    return (
        muts.where(F.col("nature_mutation").isin(*C.NATURES_RETENUES))
        .where((F.col("n_logements") == 1) & (F.col("n_locaux_activite") == 0))
        .where((F.col("n_communes") == 1) & (F.col("n_prix") == 1))
        .where(F.col("surface") >= C.SURFACE_MIN_M2)
        .where(F.col("prix") >= C.PRIX_MIN_EUR)
        .withColumn("annee", F.year("date_mutation"))
        .withColumn("neuf", F.col("nature_mutation") != "Vente")
        .withColumn("prix_m2", F.col("prix") / F.col("surface"))
        .where(F.col("prix_m2").between(C.PRIX_M2_MIN, C.PRIX_M2_MAX))
    )


def ecarter_aberrants(ventes: DataFrame) -> DataFrame:
    """Écarte les prix au m² à plus d'un facteur 3 de la médiane de la commune (même type)."""
    w = Window.partitionBy("code_commune", "type_local")
    mediane = F.percentile_approx("prix_m2", 0.5, 10_000).over(w)
    return (
        ventes.withColumn("_med", mediane)
        .where(F.col("prix_m2").between(F.col("_med") / C.ECART_MEDIANE_MAX, F.col("_med") * C.ECART_MEDIANE_MAX))
        .drop("_med")
    )


def construire(bronze: DataFrame) -> DataFrame:
    colonnes = [
        "id_mutation", "date_mutation", "annee", "nature_mutation", "neuf",
        "code_departement", "code_commune", "nom_commune", "type_local",
        "surface", "pieces", "prix", "prix_m2", "longitude", "latitude",
    ]
    return ecarter_aberrants(ventes_simples(mutations(bronze))).select(*colonnes)
