"""API de demostración; en Colab se utiliza TestClient, sin servidor público."""
import hmac
import json
import logging
import os
from time import perf_counter

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import APIKeyHeader

from motor import EntradaVenta, cargar_modelo, predecir

app = FastAPI(title="Tienda inteligente", version="1.0")
cabecera_clave = APIKeyHeader(name="X-API-Key", auto_error=False)
logger = logging.getLogger("tienda_api")


def comprobar_clave(clave=Depends(cabecera_clave)):
    esperada = os.environ.get("API_ACCESS_KEY", "")
    if not esperada:
        raise HTTPException(503, "Falta configurar API_ACCESS_KEY en el servidor.")
    if not clave or not hmac.compare_digest(clave, esperada):
        raise HTTPException(401, "Clave de acceso incorrecta o ausente.")


@app.middleware("http")
async def medir_solicitud(request, call_next):
    inicio = perf_counter()
    respuesta = await call_next(request)
    milisegundos = round((perf_counter() - inicio) * 1000, 3)
    respuesta.headers["X-Tiempo-ms"] = str(milisegundos)
    logger.info(json.dumps({"ruta": request.url.path, "estado": respuesta.status_code, "tiempo_ms": milisegundos}))
    return respuesta


@app.get("/salud")
def salud():
    try:
        modelo = cargar_modelo()
    except (OSError, ValueError, KeyError):
        raise HTTPException(503, "Modelo no disponible.")
    return {"estado": "disponible", "version_modelo": modelo["version"]}


@app.post("/predecir", dependencies=[Depends(comprobar_clave)])
def prediccion(datos: EntradaVenta):
    try:
        return predecir(datos)
    except (OSError, ValueError, KeyError):
        raise HTTPException(503, "No se pudo consultar el modelo.")
