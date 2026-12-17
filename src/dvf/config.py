"""Paramètres partagés par les tâches du pipeline."""

DEPARTEMENTS_IDF = ("75", "77", "78", "91", "92", "93", "94", "95")
ANNEES = (2021, 2022, 2023, 2024, 2025)
URL_DVF = "https://files.data.gouv.fr/geo-dvf/latest/csv/{annee}/departements/{dep}.csv.gz"

NATURES_RETENUES = ("Vente", "Vente en l'état futur d'achèvement")
TYPES_LOGEMENT = ("Appartement", "Maison")

# Bornes de nettoyage, mesurées sur les ventes IDF 2021-2025 (voir README).
SURFACE_MIN_M2 = 9.0
PRIX_MIN_EUR = 10_000.0
PRIX_M2_MIN = 300.0
PRIX_M2_MAX = 40_000.0
ECART_MEDIANE_MAX = 3.0  # on garde [médiane / 3 ; médiane x 3] par commune et type

# Fiabilité d'une médiane selon le nombre de ventes.
SEUIL_SOLIDE = 50
SEUIL_INDICATIF = 20

BUDGET_EUR = 300_000
