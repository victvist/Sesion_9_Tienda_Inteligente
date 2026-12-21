"""Base sintética de 600 días; sin datos de personas."""
import numpy as np
import pandas as pd


def crear_base(n=600, semilla=42):
    generador = np.random.default_rng(semilla)
    fechas = pd.date_range("2025-01-01", periods=n + 7, freq="D")
    ventas_pasadas = [40.0] * 7
    filas = []
    for fecha in fechas:
        promocion = int(generador.random() < 0.30)
        precio = float(generador.choice([200, 220, 240, 260, 280, 300]))
        fin_de_semana = int(fecha.dayofweek >= 5)
        ayer = float(ventas_pasadas[-1])
        promedio = float(np.mean(ventas_pasadas[-7:]))
        # Fórmula ficticia: crea una señal que el modelo puede aprender.
        # El objetivo del día todavía NO se usa para construir sus entradas.
        esperadas = (
            16 + 0.20 * ayer + 0.35 * promedio
            - 0.10 * (precio - 250) + 11 * promocion + 8 * fin_de_semana
        )
        vendidas = int(max(0, np.rint(esperadas + generador.normal(0, 6))))
        filas.append({
            "fecha": fecha,
            "precio": precio,
            "promocion": promocion,
            "ventas_ayer": ayer,
            "promedio_7_dias": round(promedio, 4),
            "fin_de_semana": fin_de_semana,
            "unidades_vendidas": vendidas,
        })
        ventas_pasadas.append(vendidas)
    return pd.DataFrame(filas).iloc[7:].reset_index(drop=True)


DICCIONARIO = pd.DataFrame([
    ("fecha", "Fecha a predecir; filas ordenadas del pasado al futuro."),
    ("precio", "Precio unitario en MXN que se planea aplicar ese día."),
    ("promocion", "0 = sin promoción; 1 = con promoción."),
    ("ventas_ayer", "Unidades realmente vendidas el día anterior."),
    ("promedio_7_dias", "Media de los 7 días anteriores; excluye el día objetivo."),
    ("fin_de_semana", "1 = sábado o domingo; 0 = lunes a viernes."),
    ("unidades_vendidas", "Ventas reales del día. Es lo que queremos estimar."),
], columns=["columna", "significado"])
