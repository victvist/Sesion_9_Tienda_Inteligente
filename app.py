"""Interfaz didáctica. Ejecutar con: streamlit run app.py"""
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
import json
from time import perf_counter
from uuid import uuid4

import numpy as np
import pandas as pd
import streamlit as st

from motor import RAIZ, EntradaVenta, cargar_modelo, predecir

st.set_page_config(page_title="Tienda inteligente | Sesión 9", page_icon="🛍️", layout="wide")
st.markdown("""<style>
.stApp {background: radial-gradient(ellipse at top right, #103b4a 0%, #081521 60%);}
[data-testid="stMetric"] {background:#102b39; border:1px solid #205466; border-radius:14px; padding:16px;}
.hero {padding:24px; border-radius:18px; border:1px solid #237181;
background:linear-gradient(120deg,#102747,#0a4242); margin-bottom:18px;}
.hero h1 {font-size:2.2rem; margin:0;} .hero p {color:#bcdee4; margin-bottom:0;}
</style>""", unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>🛍️ Tienda inteligente</h1><p>Estima ventas, revisa resultados y observa cómo funciona una aplicación de IA.</p></div>', unsafe_allow_html=True)

try:
    modelo = cargar_modelo()
    metricas = json.loads((RAIZ / "artifacts" / "metricas.json").read_text(encoding="utf-8"))
    base = pd.read_csv(RAIZ / "artifacts" / "base_ventas.csv", parse_dates=["fecha"])
except (OSError, ValueError, KeyError):
    st.error("Faltan archivos del modelo. Ejecuta el notebook y sube también la carpeta artifacts a GitHub.")
    st.stop()

if "consultas" not in st.session_state:
    st.session_state.consultas = []

with st.sidebar:
    st.header("Sesión 9 · MLOps")
    st.caption("Datos ficticios. Demostración para clase.")
    st.metric("Versión del modelo", modelo["version"])
    st.metric("MAE en prueba", f"{metricas['MAE']:.2f} unidades")
    st.caption("Error absoluto medio en los 120 días reservados; no es una garantía para cada predicción.")
    st.write("**Entrenamiento:** 480 días")
    st.write("**Prueba:** 120 días posteriores")
    st.caption("No utiliza Apps Script ni una API de IA generativa.")

tab_pred, tab_hist, tab_mon, tab_info = st.tabs(["Hacer predicción", "Histórico", "Monitoreo", "Cómo funciona"])

with tab_pred:
    st.subheader("¿Cuántas unidades podríamos vender mañana?")
    st.write("Introduce información disponible antes de conocer las ventas del día que vas a estimar.")
    with st.form("formulario_ventas"):
        izquierda, derecha = st.columns(2)
        with izquierda:
            fecha = st.date_input("Fecha que quieres estimar", value=date.today() + timedelta(days=1), key="fecha")
            precio = st.number_input("Precio unitario (MXN)", min_value=100.0, max_value=500.0, value=250.0, step=5.0, key="precio")
            promocion = st.selectbox("¿Habrá promoción?", ["No", "Sí"], key="promocion")
        with derecha:
            ayer = st.number_input("Unidades vendidas el día anterior", min_value=0.0, max_value=500.0, value=float(base.iloc[-1]["unidades_vendidas"]), step=1.0, key="ayer")
            promedio = st.number_input("Promedio diario de los 7 días anteriores", min_value=0.0, max_value=500.0, value=round(float(base.tail(7)["unidades_vendidas"].mean()), 2), step=1.0, key="promedio")
            st.caption("El día objetivo no se incluye en ese promedio. Para varios días futuros habría que actualizar el historial.")
        enviar = st.form_submit_button("Predecir ventas", type="primary")
    if enviar:
        inicio = perf_counter()
        entrada = EntradaVenta(precio=precio, promocion=int(promocion == "Sí"), ventas_ayer=ayer, promedio_7_dias=promedio, fin_de_semana=int(fecha.weekday() >= 5))
        salida = predecir(entrada, modelo)
        registro = {
            "id_consulta": uuid4().hex[:10], "fecha_utc": datetime.now(timezone.utc).isoformat(),
            "fecha_objetivo": fecha.isoformat(), **entrada.model_dump(),
            "prediccion": salida["unidades_estimadas"], "version_modelo": salida["version_modelo"],
            "tiempo_ms": round((perf_counter() - inicio) * 1000, 3), "ventas_reales": None,
        }
        st.session_state.consultas.append(registro)
        st.session_state.consultas = st.session_state.consultas[-200:]
        st.session_state.ultima_salida = salida
    if "ultima_salida" in st.session_state:
        salida = st.session_state.ultima_salida
        st.metric("Venta diaria estimada", f"≈ {salida['unidades_redondeadas']} unidades")
        st.caption("Resultado de la última consulta enviada. Cambiar un campo requiere volver a pulsar el botón.")
        for aviso in salida["advertencias"]:
            st.warning(aviso)
        st.info("La estimación procede de una tienda ficticia. No representa una promesa de venta ni demuestra que una promoción cause ese resultado.")

with tab_hist:
    st.subheader("La base que utilizamos")
    st.caption("600 registros completos. Los primeros 480 entrenan el modelo; los últimos 120 permiten evaluarlo.")
    st.line_chart(base.set_index("fecha")[["unidades_vendidas"]], color="#26b3a7")
    st.dataframe(base, hide_index=True, width="stretch")
    st.download_button("Descargar base en Excel", (RAIZ / "artifacts" / "Base_Ventas_600.xlsx").read_bytes(), file_name="Base_Ventas_600.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.download_button("Descargar informe de evaluación", (RAIZ / "artifacts" / "Informe_Resultados.xlsx").read_bytes(), file_name="Informe_Resultados.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

with tab_mon:
    st.subheader("Monitoreo de esta sesión")
    st.caption("Solo muestra tus últimas 200 consultas de esta sesión del navegador. No es un registro global ni permanente; descárgalo antes de cerrar o reiniciar.")
    registros = st.session_state.consultas
    if not registros:
        st.info("Haz primero una predicción en la primera pestaña.")
    else:
        with st.form("agregar_observacion"):
            st.write("**Cuando conozcas la venta real, regístrala aquí.** En clase puedes introducir una cifra ficticia para practicar.")
            id_seleccionado = st.selectbox("Consulta que quieres completar", [r["id_consulta"] for r in registros], format_func=lambda identificador: next(f"{r['fecha_objetivo']} · estimadas {r['prediccion']} · {identificador}" for r in registros if r["id_consulta"] == identificador))
            real = st.number_input("Unidades realmente vendidas", min_value=0, max_value=500, value=40, step=1, key="venta_real")
            guardar = st.form_submit_button("Guardar venta real")
        if guardar:
            for registro in registros:
                if registro["id_consulta"] == id_seleccionado:
                    registro["ventas_reales"] = int(real)
            st.success("Observación guardada en esta sesión.")
        tabla = pd.DataFrame(registros)
        tabla["ventas_reales"] = pd.to_numeric(tabla["ventas_reales"], errors="coerce")
        tabla["error_absoluto"] = (tabla["ventas_reales"] - tabla["prediccion"]).abs()
        c1, c2, c3 = st.columns(3)
        c1.metric("Consultas conservadas", len(tabla))
        c2.metric("Cálculo medio", f"{tabla['tiempo_ms'].mean():.2f} ms")
        observadas = tabla.dropna(subset=["ventas_reales"])
        c3.metric("Casos con venta real", len(observadas))
        st.caption("El tiempo corresponde al cálculo en el servidor; excluye red y carga de la página. No permite concluir cuántos usuarios simultáneos soporta el servicio.")
        if len(observadas):
            st.metric("MAE de los casos completados aquí", f"{observadas['error_absoluto'].mean():.2f} unidades")
            st.caption("Con pocos casos, y especialmente con cifras inventadas en clase, este MAE solo ilustra el procedimiento.")
        st.dataframe(tabla, hide_index=True, width="stretch")
        memoria = BytesIO()
        with pd.ExcelWriter(memoria, engine="openpyxl") as escritor:
            tabla.to_excel(escritor, index=False, sheet_name="Consultas_sesion")
        st.download_button("Descargar mis consultas en Excel", memoria.getvalue(), file_name="Consultas_Mi_Sesion.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.download_button("Descargar mis consultas en CSV", tabla.to_csv(index=False).encode("utf-8-sig"), file_name="Consultas_Mi_Sesion.csv", mime="text/csv")

with tab_info:
    st.subheader("Del notebook a una aplicación")
    st.markdown("""
1. **Colab:** crea datos, aprende un modelo y mide sus errores.
2. **Modelo guardado:** conserva los parámetros aprendidos en un archivo JSON.
3. **Streamlit:** recibe tus datos y usa ese mismo modelo, sin volver a entrenarlo.
4. **FastAPI:** ofrece otra forma de consultar el mismo cálculo; se prueba por separado en Colab.
5. **GitHub Actions:** ejecuta pruebas antes de integrar cambios en la rama publicada.

Esta versión no llama a una API pública de FastAPI, no usa Gemini y no entrena automáticamente cuando escribes datos nuevos.
Las alertas por valores fuera del intervalo observado invitan a revisar; no demuestran por sí solas que el modelo haya dejado de funcionar.
""")
