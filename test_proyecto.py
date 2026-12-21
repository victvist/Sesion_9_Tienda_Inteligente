"""Pruebas de comportamiento para Colab y GitHub Actions."""
import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from api import app
from datos import crear_base
from motor import CARACTERISTICAS, EntradaVenta, cargar_modelo, predecir

EJEMPLO = {"precio": 250, "promocion": 0, "ventas_ayer": 40, "promedio_7_dias": 40, "fin_de_semana": 0}


def test_historial_sin_ventas_del_dia_objetivo():
    base = crear_base()
    assert len(base) == 600
    assert base["fecha"].is_monotonic_increasing
    np.testing.assert_allclose(base["ventas_ayer"].iloc[1:], base["unidades_vendidas"].iloc[:-1])
    promedio = base["unidades_vendidas"].shift(1).rolling(7).mean()
    np.testing.assert_allclose(base["promedio_7_dias"].iloc[7:], promedio.iloc[7:], atol=0.0001)


def test_exportacion_conserva_el_modelo():
    base = crear_base()
    modelo = cargar_modelo()
    pipeline = make_pipeline(StandardScaler(), Ridge(alpha=1.0))
    pipeline.fit(base.iloc[:480][CARACTERISTICAS], base.iloc[:480]["unidades_vendidas"])
    pred = pipeline.predict(base.iloc[480:][CARACTERISTICAS])
    exportada = [predecir(f, modelo)["unidades_estimadas"] for f in base.iloc[480:][CARACTERISTICAS].to_dict("records")]
    np.testing.assert_allclose(exportada, np.maximum(0, pred), atol=0.00501, rtol=0)


@pytest.mark.parametrize("campo,valor", [("precio", -10), ("ventas_ayer", -1), ("promocion", 3), ("precio", float("nan"))])
def test_rechaza_datos_invalidos(campo, valor):
    datos = {**EJEMPLO, campo: valor}
    with pytest.raises(ValidationError):
        EntradaVenta(**datos)


def test_advierte_fuera_de_rangos_observados():
    salida = predecir({**EJEMPLO, "precio": 490})
    assert any("precio" in a for a in salida["advertencias"])
    assert salida["unidades_estimadas"] >= 0


def test_api_salud_y_prediccion(monkeypatch):
    monkeypatch.setenv("API_ACCESS_KEY", "clave-exclusiva-de-pruebas")
    with TestClient(app) as cliente:
        salud = cliente.get("/salud")
        assert salud.status_code == 200
        respuesta = cliente.post("/predecir", json=EJEMPLO, headers={"X-API-Key": "clave-exclusiva-de-pruebas"})
        assert respuesta.status_code == 200
        assert respuesta.json() == predecir(EJEMPLO)
        assert float(respuesta.headers["X-Tiempo-ms"]) >= 0


def test_api_rechaza_clave_incorrecta_y_datos_negativos(monkeypatch):
    monkeypatch.setenv("API_ACCESS_KEY", "clave-exclusiva-de-pruebas")
    with TestClient(app) as cliente:
        assert cliente.post("/predecir", json=EJEMPLO).status_code == 401
        assert cliente.post("/predecir", json=EJEMPLO, headers={"X-API-Key": "incorrecta"}).status_code == 401
        assert cliente.post("/predecir", json={**EJEMPLO, "precio": -20}, headers={"X-API-Key": "clave-exclusiva-de-pruebas"}).status_code == 422


def test_api_no_funciona_sin_configurar_clave(monkeypatch):
    monkeypatch.delenv("API_ACCESS_KEY", raising=False)
    with TestClient(app) as cliente:
        assert cliente.post("/predecir", json=EJEMPLO).status_code == 503


def test_streamlit_predice_y_registra_venta_real():
    from streamlit.testing.v1 import AppTest
    interfaz = AppTest.from_file("app.py", default_timeout=30).run()
    assert not interfaz.exception
    interfaz.number_input(key="precio").set_value(250.0)
    interfaz.number_input(key="ayer").set_value(40.0)
    interfaz.number_input(key="promedio").set_value(40.0)
    next(b for b in interfaz.button if b.label == "Predecir ventas").click().run()
    assert not interfaz.exception
    assert len(interfaz.session_state["consultas"]) == 1
    interfaz.number_input(key="venta_real").set_value(43)
    next(b for b in interfaz.button if b.label == "Guardar venta real").click().run()
    assert not interfaz.exception
    assert interfaz.session_state["consultas"][0]["ventas_reales"] == 43
