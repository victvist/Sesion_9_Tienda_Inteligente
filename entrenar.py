"""Entrena, evalúa y exporta el modelo y el informe Excel."""
import json
import platform
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from openpyxl.drawing.image import Image
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from datos import crear_base, DICCIONARIO
from motor import CARACTERISTICAS, RAIZ, predecir


def entrenar(raiz=RAIZ, version_modelo="v1", alpha=1.0):
    raiz = Path(raiz)
    carpeta = raiz / "artifacts"
    carpeta.mkdir(parents=True, exist_ok=True)
    base = crear_base()
    corte = 480
    entrenamiento, prueba = base.iloc[:corte], base.iloc[corte:]
    X_ent = entrenamiento[CARACTERISTICAS]
    y_ent = entrenamiento["unidades_vendidas"]
    X_prueba = prueba[CARACTERISTICAS]
    y_prueba = prueba["unidades_vendidas"]

    modelo = make_pipeline(StandardScaler(), Ridge(alpha=alpha))
    modelo.fit(X_ent, y_ent)
    pred = np.maximum(0, modelo.predict(X_prueba))
    referencia = prueba["ventas_ayer"].to_numpy()
    metricas = {
        "version": version_modelo,
        "filas": len(base), "entrenamiento": len(entrenamiento), "prueba": len(prueba),
        "MAE": float(mean_absolute_error(y_prueba, pred)),
        "RMSE": float(np.sqrt(mean_squared_error(y_prueba, pred))),
        "R2": float(r2_score(y_prueba, pred)),
        "MAE_referencia_ayer": float(mean_absolute_error(y_prueba, referencia)),
        "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "semilla": 42, "alpha_ridge": alpha,
        "entrenamiento_hasta": str(entrenamiento["fecha"].max().date()),
        "prueba_desde": str(prueba["fecha"].min().date()),
        "tipo_evaluacion": "Un día por adelantado, con historial real disponible.",
        "datos": "Sintéticos; finalidad didáctica.",
    }
    escalador = modelo.named_steps["standardscaler"]
    regresion = modelo.named_steps["ridge"]
    exportado = {
        "version": version_modelo, "tipo": "StandardScaler + Ridge",
        "caracteristicas": CARACTERISTICAS,
        "media": escalador.mean_.tolist(), "escala": escalador.scale_.tolist(),
        "coeficientes": regresion.coef_.tolist(), "intercepto": float(regresion.intercept_),
        "rangos_entrenamiento": {
            c: {"min": float(X_ent[c].min()), "max": float(X_ent[c].max())}
            for c in CARACTERISTICAS
        },
        "entrenado_con": {
            "python": platform.python_version(),
            **{p: version(p) for p in ["numpy", "pandas", "scikit-learn"]},
        },
    }
    # Comprueba que la versión transportable conserva las predicciones.
    pred_exportadas = np.array([
        predecir(fila, exportado)["unidades_estimadas"]
        for fila in X_prueba.to_dict("records")
    ])
    assert np.allclose(pred_exportadas, pred, atol=0.00501, rtol=0)
    (carpeta / "modelo.json").write_text(json.dumps(exportado, indent=2, ensure_ascii=False), encoding="utf-8")
    (carpeta / "metricas.json").write_text(json.dumps(metricas, indent=2, ensure_ascii=False), encoding="utf-8")
    base.to_csv(carpeta / "base_ventas.csv", index=False)
    with pd.ExcelWriter(carpeta / "Base_Ventas_600.xlsx", engine="openpyxl") as escritor:
        base.to_excel(escritor, sheet_name="Ventas_600", index=False)
        DICCIONARIO.to_excel(escritor, sheet_name="Diccionario", index=False)
    resultados = prueba.copy()
    resultados["prediccion"] = pred.round(2)
    resultados["error_absoluto"] = np.abs(y_prueba.to_numpy() - pred).round(2)
    resultados["prediccion_referencia_ayer"] = referencia
    resultados.to_csv(carpeta / "resultados_prueba.csv", index=False)

    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.plot(base["fecha"], base["unidades_vendidas"], color="#087f8c", linewidth=1)
    ax.axvline(prueba["fecha"].iloc[0], color="#3269db", linestyle="--", label="Inicio de prueba")
    ax.set(title="600 días de ventas ficticias", xlabel="Fecha", ylabel="Unidades")
    ax.legend(); fig.tight_layout(); fig.savefig(carpeta / "01_historial.png", dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.plot(y_prueba.to_numpy(), label="Ventas reales", color="#087f8c")
    ax.plot(pred, label="Predicción", color="#3269db", alpha=0.8)
    ax.set(title="Prueba: 120 días posteriores al entrenamiento", xlabel="Día de prueba", ylabel="Unidades")
    ax.legend(); fig.tight_layout(); fig.savefig(carpeta / "02_real_prediccion.png", dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.hist(y_prueba.to_numpy() - pred, bins=16, color="#087f8c", edgecolor="white")
    ax.axvline(0, color="#3269db", linestyle="--")
    ax.set(title="Errores con signo", xlabel="Real − predicción (unidades)", ylabel="Días")
    fig.tight_layout(); fig.savefig(carpeta / "03_errores.png", dpi=150); plt.close(fig)

    with pd.ExcelWriter(carpeta / "Informe_Resultados.xlsx", engine="openpyxl") as escritor:
        base.to_excel(escritor, sheet_name="Base_600", index=False)
        resultados.to_excel(escritor, sheet_name="Prueba_120", index=False)
        pd.DataFrame(list(metricas.items()), columns=["indicador", "valor"]).to_excel(escritor, sheet_name="Metricas", index=False)
        DICCIONARIO.to_excel(escritor, sheet_name="Diccionario", index=False)
        graficas = escritor.book.create_sheet("Graficas")
        for nombre, ancla in [("01_historial.png", "A1"), ("02_real_prediccion.png", "A32"), ("03_errores.png", "A63")]:
            imagen = Image(str(carpeta / nombre)); imagen.width = 800; imagen.height = 320
            graficas.add_image(imagen, ancla)
    return base, resultados, metricas


if __name__ == "__main__":
    _, _, salida = entrenar()
    print(json.dumps(salida, indent=2, ensure_ascii=False))
