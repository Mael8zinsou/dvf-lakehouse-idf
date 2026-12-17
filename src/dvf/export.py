"""Export de la couche or en un JSON compact pour la carte (GitHub Pages)."""

import json
from datetime import UTC, datetime

CLES_TYPE = {"Appartement": "appartement", "Maison": "maison"}


def construire(prix_rows, evolution_rows, periode: str) -> dict:
    """prix_rows / evolution_rows : listes de dict (lignes des tables or)."""
    communes: dict[str, dict] = {}
    for r in prix_rows:
        c = communes.setdefault(
            r["code_commune"], {"code": r["code_commune"], "nom": r["nom_commune"], "dep": r["code_departement"]}
        )
        t = c.setdefault(CLES_TYPE[r["type_local"]], {"annees": {}})
        t["annees"][str(r["annee"])] = {
            "m2": r["prix_m2_median"], "q1": r["prix_m2_q1"], "q3": r["prix_m2_q3"],
            "n": r["n_ventes"], "neuf": r["n_ventes_neuf"], "fiab": r["fiabilite"],
            "m2_budget": r["m2_pour_budget"],
        }
    for r in evolution_rows:
        t = communes[r["code_commune"]][CLES_TYPE[r["type_local"]]]
        t["evolution_pct"] = r["evolution_pct"]
    return {
        "source": "DVF géolocalisées (DGFiP, Etalab), data.gouv.fr",
        "periode": periode,
        "budget_eur": 300_000,
        "genere_le": datetime.now(UTC).isoformat(timespec="seconds"),
        "communes": sorted(communes.values(), key=lambda c: c["code"]),
    }


def ecrire(donnees: dict, chemin: str) -> None:
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(donnees, f, ensure_ascii=False, separators=(",", ":"))
