"""Validación y predicción compartidas por Streamlit y FastAPI."""
import json
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

RAIZ = Path(__file__).resolve().parent
CARACTERISTICAS = [
    "precio", "promocion", "ventas_ayer", "promedio_7_dias", "fin_de_semana"
]


class EntradaVenta(BaseModel):
    """Los límites son reglas de esta tienda ficticia, no reglas universales."""
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    precio: Annotated[float, Field(ge=100, le=500)]
    promocion: Literal[0, 1]
    ventas_ayer: Annotated[float, Field(ge=0, le=500)]
    promedio_7_dias: Annotated[float, Field(ge=0, le=500)]
    fin_de_semana: Literal[0, 1]


def cargar_modelo(ruta=None):
    """Lee los números aprendidos; no entrena y no ejecuta archivos pickle."""
    archivo = Path(ruta) if ruta else RAIZ / "artifacts" / "modelo.json"
    modelo = json.loads(archivo.read_text(encoding="utf-8"))
    if modelo["caracteristicas"] != CARACTERISTICAS:
        raise ValueError("El orden de las columnas del modelo no coincide.")
    escala = np.asarray(modelo["escala"], dtype=float)
    if escala.shape != (len(CARACTERISTICAS),) or np.any(escala <= 0):
        raise ValueError("El archivo contiene una escala inválida.")
    return modelo


def predecir(entrada, modelo=None):
    """Reproduce StandardScaler + Ridge usando sus parámetros exportados."""
    datos = entrada if isinstance(entrada, EntradaVenta) else EntradaVenta(**entrada)
    modelo = cargar_modelo() if modelo is None else modelo
    valores = datos.model_dump()
    fila = np.array([valores[c] for c in CARACTERISTICAS], dtype=float)
    normalizada = (fila - np.array(modelo["media"])) / np.array(modelo["escala"])
    resultado = float(normalizada @ np.array(modelo["coeficientes"]) + modelo["intercepto"])
    resultado = max(0.0, resultado)
    advertencias = []
    for columna in CARACTERISTICAS:
        limites = modelo["rangos_entrenamiento"][columna]
        if not limites["min"] <= valores[columna] <= limites["max"]:
            advertencias.append(f"{columna}: valor fuera del intervalo observado al entrenar.")
    return {
        "unidades_estimadas": round(resultado, 2),
        "unidades_redondeadas": int(np.rint(resultado)),
        "version_modelo": modelo["version"],
        "advertencias": advertencias,
    }
