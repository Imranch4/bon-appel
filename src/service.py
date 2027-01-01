"""Le service de tri : il attend des demandes et répond avec la liste du matin.

Usage : .venv\\Scripts\\python -m uvicorn service:app --app-dir src
Documentation créée toute seule par FastAPI : http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager
from datetime import date

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from liste import BoampIndisponible, DateRefusee, Listes


class Annonce(BaseModel):
    idweb: str
    titre: str
    acheteur: str
    categorie: str
    confiance: float
    niveau: str
    a_verifier: bool
    correction: bool
    date_parution: date
    date_limite: str | None
    lien: str | None


class Liste(BaseModel):
    matin: date
    depuis: date
    avis_lus: int
    prepare_a: str
    ancienne: bool  # vrai si le BOAMP ne répond plus et que cette liste date de la dernière réussite
    annonces: list[Annonce]


@asynccontextmanager
async def demarrer(app: FastAPI):
    app.state.listes = Listes()  # le modèle est lu une seule fois, au démarrage
    yield


app = FastAPI(title="Bon Appel", description="Les marchés publics informatiques du matin, rangés par catégorie.",
              lifespan=demarrer)


@app.get("/sante")
def sante() -> dict[str, str]:
    """Répond si le service est prêt. L'hébergeur s'en sert pour savoir quand envoyer des visiteurs."""
    return {"etat": "prêt"}


@app.get("/annonces")
def annonces(matin: date | None = None) -> Liste:
    """La liste d'un matin. Sans date : celle d'aujourd'hui, à l'heure de Paris."""
    try:
        return Liste(**app.state.listes.du_matin(matin))
    except DateRefusee as e:
        raise HTTPException(422, str(e)) from e
    except BoampIndisponible as e:
        raise HTTPException(503, str(e)) from e
