"""Lecture des paramètres de tâche : --catalogue workspace --schema dvf."""

import argparse


def parametres(*extra: str) -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--catalogue", default="workspace")
    p.add_argument("--schema", default="dvf")
    for e in extra:
        p.add_argument(f"--{e}")
    return p.parse_known_args()[0]


def table(a: argparse.Namespace, nom: str) -> str:
    return f"{a.catalogue}.{a.schema}.{nom}"


def volume(a: argparse.Namespace) -> str:
    return f"/Volumes/{a.catalogue}/{a.schema}/brut"
