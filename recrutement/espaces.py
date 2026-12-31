"""Un espace de données par visiteur quand l'application est hébergée.

L'adresse contient l'identifiant de l'espace (?espace=…) : la garder ou la partager redonne accès aux
mêmes données. Sur sa propre machine (localhost), la base unique `recrutement.db` est utilisée.
"""

import re
import secrets
import time
from pathlib import Path
from urllib.parse import urlparse

DOSSIER = Path(__file__).parent.parent / "espaces"
DUREE = 7 * 24 * 3600  # un espace inutilisé pendant 7 jours est effacé
IDENTIFIANT = re.compile(r"[0-9a-f]{16}")


def heberge(url: str | None) -> bool:
    return bool(url) and urlparse(url).hostname not in ("localhost", "127.0.0.1", "0.0.0.0", "::1", None)


def nouvel_identifiant() -> str:
    return secrets.token_hex(8)


def valide(identifiant) -> bool:
    return isinstance(identifiant, str) and IDENTIFIANT.fullmatch(identifiant) is not None


def chemin(identifiant: str) -> Path:
    if not valide(identifiant):
        raise ValueError("identifiant d'espace invalide")
    DOSSIER.mkdir(exist_ok=True)
    return DOSSIER / f"{identifiant}.db"


def nettoyer() -> None:
    """Efface les espaces inutilisés."""
    for fichier in DOSSIER.glob("*.db"):
        try:
            if time.time() - fichier.stat().st_mtime > DUREE:
                fichier.unlink()
        except OSError:
            pass  # déjà effacé, ou en cours d'utilisation
