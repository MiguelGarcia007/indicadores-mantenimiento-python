"""Pruebas de los indicadores con casos pequeños que se pueden calcular a mano."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from generar_datos import simular  # noqa: E402
from indicadores import mtbf_mttr, oee, pareto  # noqa: E402


def _turno(plan, marcha, producidas, buenas, vel=12_000):
    return {"tiempo_planificado_min": plan, "tiempo_marcha_min": marcha,
            "botellas_producidas": producidas, "botellas_buenas": buenas, "vel_ideal_bph": vel}


def test_oee_caso_a_mano():
    # 480 min planificados, 432 en marcha -> D = 0,90
    # ideal = 432/60 * 12000 = 86 400; producidas 69 120 -> R = 0,80
    # buenas 67 737,6 ~ 67 738 -> C ~ 0,98
    df = pd.DataFrame([_turno(480, 432, 69_120, 67_738)])
    r = oee(df)
    assert r["Disponibilidad"] == pytest.approx(0.90)
    assert r["Rendimiento"] == pytest.approx(0.80)
    assert r["Calidad"] == pytest.approx(0.98, abs=1e-4)
    assert r["OEE"] == pytest.approx(0.90 * 0.80 * 0.98, abs=1e-4)


def test_oee_es_producto_de_factores():
    df = pd.DataFrame([_turno(480, 400, 70_000, 69_000), _turno(420, 410, 75_000, 74_500)])
    r = oee(df)
    assert r["OEE"] == pytest.approx(r["Disponibilidad"] * r["Rendimiento"] * r["Calidad"])


def test_oee_suma_turnos_no_promedia():
    # El OEE de varios turnos se calcula con sumas (ponderado), no con el promedio de cada turno
    df = pd.DataFrame([_turno(480, 480, 96_000, 96_000), _turno(60, 30, 6_000, 6_000)])
    assert oee(df)["Disponibilidad"] == pytest.approx(510 / 540)


def test_mtbf_mttr():
    paradas = pd.DataFrame({
        "equipo": ["Llenadora", "Llenadora", "Tapadora", "Línea"],
        "tipo": ["Falla", "Falla", "Falla", "Planificada"],
        "causa": ["a", "b", "c", "Limpieza CIP"],
        "duracion_min": [20.0, 40.0, 10.0, 45.0],
    })
    t = mtbf_mttr(paradas, horas_operacion=100)
    assert t.loc["Llenadora", "fallas"] == 2
    assert t.loc["Llenadora", "MTBF_h"] == pytest.approx(50)
    assert t.loc["Llenadora", "MTTR_min"] == pytest.approx(30)
    assert t.loc["Tapadora", "MTBF_h"] == pytest.approx(100)
    assert "Línea" not in t.index            # las paradas planificadas no son fallas
    assert t.index[0] == "Llenadora"         # ordenado de menor a mayor MTBF


def test_pareto_ordenado_y_acumulado():
    paradas = pd.DataFrame({
        "equipo": ["A", "A", "B", "C"],
        "tipo": ["Falla"] * 4,
        "causa": ["x", "x", "y", "z"],
        "duracion_min": [30.0, 30.0, 25.0, 15.0],
    })
    p = pareto(paradas)
    assert list(p.index) == ["A: x", "B: y", "C: z"]
    assert list(p["minutos"]) == [60, 25, 15]
    assert p["acumulado_%"].iloc[-1] == pytest.approx(100)
    assert p["acumulado_%"].is_monotonic_increasing


def test_simulacion_reproducible_y_coherente():
    p1, d1 = simular(np.random.default_rng(7))
    p2, d2 = simular(np.random.default_rng(7))
    pd.testing.assert_frame_equal(d1, d2)
    pd.testing.assert_frame_equal(p1, p2)
    assert len(d1) == 30 * 3
    assert (d1["tiempo_marcha_min"] <= d1["tiempo_planificado_min"]).all()
    assert (d1["botellas_buenas"] <= d1["botellas_producidas"]).all()
    r = oee(d1)
    assert 0 < r["OEE"] < 1
