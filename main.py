from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from typing import Optional
from dotenv import load_dotenv
from psycopg.rows import dict_row
import psycopg
import json
import httpx
import os
from fastapi.staticfiles import StaticFiles

load_dotenv()

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
INSEE_API_KEY = os.getenv("INSEE_API_KEY")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# morceaux de requête utilisé plusieurs fois
PARCELLE_SELECT = """
SELECT
  p.id,
  p."IDU",
  p.code_insee,
  p.commune,
  p."COM_ABS",
  p.section_api,
  p.numero_api,
  p.contenance_api,
  p.siren,
  ST_AsGeoJSON(ST_Transform(p.geom, 4326)) AS geom_geojson
FROM parcelle_fusion p
"""

# onnexion à Postgres
def get_conn():
    return psycopg.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )


def fetch_one_parcelle(sql: str, params: tuple):
    """
    Exécute une requête SQL pour des points des coordonnées et converti la ligne en dictionnaire
    
    Args:
        sql: requête SQL
        params: paramètres necessaire pour la requête
    """
    with get_conn() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, params)
            return cur.fetchone()


def get_sirene_infos(siren):
    """
    Récupère les informations d'une entreprise à partir de son SIREN via l'API SIRENE de l'INSEE.

    Vérifie la validité du SIREN, appelle l'API et retourne les informations
    principales de l'entreprise sous forme de dictionnaire.

    Args:
        siren: n° SIREN
    """

    if not siren:
        return None

    if not siren.isdigit() or len(siren) != 9:
        return None

    url = f"https://api.insee.fr/api-sirene/3.11/siren/{siren}"
    headers = {
        "X-INSEE-Api-Key-Integration": INSEE_API_KEY
    }

    # Appel API
    response = httpx.get(url, headers=headers, timeout=10)
    # Déclenche une erreur si le statut HTTP n'est pas 200
    response.raise_for_status()
     # Conversion de la réponse JSON en dictionnaire Python
    payload = response.json()

    unite = payload.get("uniteLegale", {})
    periodes = unite.get("periodesUniteLegale", [])

    # Recherche la période actuelle (sans date de fin)
    periode_courante = next((p for p in periodes if p.get("dateFin") is None), None)

    # Si aucune période actuelle n'est trouvée, prend la première
    if periode_courante is None and periodes:
        periode_courante = periodes[0]

    # infos souhaitées
    return {
        "siren": unite.get("siren"),
        "denomination": (
            periode_courante.get("denominationUniteLegale")
            or unite.get("denominationUniteLegale")
        ),
        "categorie_juridique": (
            periode_courante.get("categorieJuridiqueUniteLegale")
            or unite.get("categorieJuridiqueUniteLegale")
        ),
        "activite": (
            periode_courante.get("activitePrincipaleUniteLegale")
            or unite.get("activitePrincipaleUniteLegale")
        ),
        "date_creation": unite.get("dateCreationUniteLegale"),
        "categorie_entreprise": unite.get("categorieEntreprise")
    }


def build_parcelle_response(row):
    """
    formate les réponses pour le frontend

    Args:
        row: ligne retournée par Postgres
    """
    if not row:
        return {"found": False}

    siren = row["siren"]
    sirene_infos = get_sirene_infos(siren) if siren else None

    return {
        "found": True,
        "code_insee": row["code_insee"],
        "commune": row["commune"],
        "com_abs": row["COM_ABS"],
        "section": row["section_api"],
        "numero": row["numero_api"],
        "contenance": row["contenance_api"],
        "siren": siren,
        "sirene_infos": sirene_infos,
        "geometry": json.loads(row["geom_geojson"])
    }


@app.get("/")
def map():
    """
    Route vers index.html.
    """
    return FileResponse(os.path.join(BASE_DIR, "index.html"))



@app.get("/parcelle")
def get_parcelle(lon: float = Query(...), lat: float = Query(...)):
    """
    Retourne la parcelle correspondant aux coordonnées (lon, lat)
    """
    sql = PARCELLE_SELECT + """
    WHERE ST_Intersects(
        p.geom,
        ST_Transform(ST_SetSRID(ST_Point(%s, %s), 4326), 2154))
    LIMIT 1;
    """
    row = fetch_one_parcelle(sql, (lon, lat))
    return build_parcelle_response(row)



@app.get("/recherche-parcelle")
def recherche_parcelle(code_insee: str = Query(...), section: str = Query(...), 
                       numero: str = Query(...), com_abs: Optional[str] = Query(None)):
    """
    Recherche une parcelle à partir de ses infos

    Args:
        code_insee: code INSEE de la commune
        section: section cadastrale
        numero: numéro de parcelle
        com_abs: code de commune absorbée (optionnel)
    """
    code_insee = code_insee.strip()
    section = section.strip().upper()
    numero = numero.strip()
    com_abs_recherche = com_abs.strip() if com_abs and com_abs.strip() else "000"

    sql = PARCELLE_SELECT + """
    WHERE TRIM(p.code_insee) = %s
        AND UPPER(TRIM(p.section_api)) = %s
        AND TRIM(p.numero_api) = %s
        AND TRIM(p."COM_ABS") = %s
    LIMIT 1;
     """

    row = fetch_one_parcelle(sql, (code_insee, section, numero, com_abs_recherche))
    return build_parcelle_response(row)
  


@app.get("/parcelles")
def get_parcelles(xmin: float = Query(...), ymin: float = Query(...), xmax: float = Query(...), 
                  ymax: float = Query(...), avec_siren: bool = Query(False)):
    """
    Retourne les parcelles situées visible sur la carte.

    La réponse est construite directement au format GeoJSON FeatureCollection
    pour être affichée par Leaflet.

    Args:
        xmin: longitude minimale
        ymin: latitude minimale
        xmax: longitude maximale
        ymax: latitude maximale
        avec_siren: si True, ne retourne que les parcelles avec SIREN
    """
    sql = """
    SELECT json_build_object(
        'type', 'FeatureCollection',
        'features', COALESCE(json_agg(feature), '[]'::json)
    )
    FROM (
        SELECT json_build_object(
            'type', 'Feature',
            'geometry', ST_AsGeoJSON(ST_Transform(p.geom, 4326))::json,
            'properties', json_build_object(
            'id', p.id,
            'idu', p."IDU",
            'code_insee', p.code_insee,
            'commune', p.commune,
            'section', p.section_api,
            'numero', p.numero_api,
            'contenance', p.contenance_api,
            'siren', p.siren)) 
        AS feature
        FROM parcelle_fusion p
        WHERE p.geom && ST_Transform(
            ST_MakeEnvelope(%s, %s, %s, %s, 4326),2154)
        AND (%s = FALSE OR p.siren IS NOT NULL)
        LIMIT 100000) 
        AS sub;
"""
    

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (xmin, ymin, xmax, ymax, avec_siren))
            row = cur.fetchone()

    return row[0]



