import json
import re
from datetime import date

from .corpus import DATA


def serial_from(question):
    match = re.search(r"\b[A-Z]{1,8}\d{2,8}-[A-Z0-9]{2,16}\b", question.upper())
    return match.group() if match else None


def consulter_garantie(numero: str | None = None, *, today=None):
    """Consulte le registre fictif par numéro de série."""
    numero = (numero or "").strip().upper()
    if not numero:
        return {"statut": "manquant", "reponse": "Indiquez le numéro de série (ex. PX200-0042)."}
    registre = json.loads((DATA / "garanties.json").read_text(encoding="utf-8"))
    if numero not in registre:
        return {"statut": "inconnu", "reponse": f"{numero} est inconnu du registre fictif."}
    expiration = date.fromisoformat(registre[numero])
    active = (today or date.today()) <= expiration
    statut = "actif" if active else "expire"
    reponse = "active jusqu'au" if active else "expirée depuis le"
    return {
        "statut": statut, "expiration": expiration.isoformat(),
        "reponse": f"Garantie {reponse} {expiration:%d/%m/%Y} pour {numero} (registre fictif).",
    }
