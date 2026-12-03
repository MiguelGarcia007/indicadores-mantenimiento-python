"""
Genera datos SIMULADOS de 30 días de una línea de embotellado (3 turnos de 8 h).

La línea tiene 5 equipos en serie. Si uno se detiene, se detiene toda la línea.
Salidas:
  datos/paradas.csv     -> cada parada: fecha, turno, equipo, tipo, causa, duración
  datos/produccion.csv  -> por turno: tiempo planificado, botellas producidas y buenas

Los parámetros (frecuencia de fallas, tiempos de reparación, velocidad) son supuestos
razonables para una línea de bebidas; no son datos de una empresa real.
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEMILLA = 7            # misma semilla = mismos datos en cada ejecución
DIAS = 30
TURNOS = ["A", "B", "C"]          # A 06–14, B 14–22, C 22–06
MIN_TURNO = 8 * 60
VEL_IDEAL_BPH = 12_000            # botellas por hora a velocidad nominal

# equipo: (fallas por hora de operación, media de reparación en min, causas posibles con su peso)
EQUIPOS = {
    "Llenadora": (0.030, 28, {"Válvula de llenado con fuga": 3, "Nivel de llenado fuera de rango": 4,
                              "Atasco en estrella de entrada": 3}),
    "Tapadora": (0.025, 18, {"Atasco en alimentador de tapas": 5, "Torque de cabezal desajustado": 3}),
    "Etiquetadora": (0.045, 15, {"Sensor de etiqueta sucio": 5, "Rollo mal tensado": 3,
                                 "Falta de pegamento": 2}),
    "Transportador": (0.035, 12, {"Botellas caídas en curva": 6, "Banda floja": 2,
                                  "Disparo térmico del motorreductor": 2}),
    "Paletizadora": (0.020, 35, {"Error de patrón de capa": 3, "Falla de sensor de presencia": 4,
                                 "Atasco de pallet": 3}),
}

# Paradas planificadas por turno: (causa, probabilidad de ocurrir en el turno, duración en min)
PLANIFICADAS = [
    ("Limpieza CIP", 0.33, 45),
    ("Cambio de formato", 0.15, 60),
    ("Mantenimiento preventivo", 0.10, 90),
]


def simular(rng: np.random.Generator) -> tuple[pd.DataFrame, pd.DataFrame]:
    paradas, produccion = [], []
    fechas = pd.date_range("2026-05-04", periods=DIAS, freq="D")

    for fecha in fechas:
        for turno in TURNOS:
            # 1) Paradas planificadas: reducen el tiempo planificado de producción
            t_plan_paradas = 0
            for causa, prob, dur in PLANIFICADAS:
                if rng.random() < prob:
                    paradas.append([fecha.date(), turno, "Línea", "Planificada", causa, dur])
                    t_plan_paradas += dur
            t_planificado = MIN_TURNO - t_plan_paradas

            # 2) Fallas: proceso de Poisson por equipo, según su tasa de fallas
            t_fallas = 0
            for equipo, (tasa_h, mttr, causas) in EQUIPOS.items():
                n = rng.poisson(tasa_h * t_planificado / 60)
                nombres, pesos = list(causas), np.array(list(causas.values()), float)
                for _ in range(n):
                    causa = rng.choice(nombres, p=pesos / pesos.sum())
                    # reparación con distribución lognormal (muchas cortas, pocas largas)
                    dur = float(np.clip(rng.lognormal(np.log(mttr), 0.5), 3, 240))
                    paradas.append([fecha.date(), turno, equipo, "Falla", causa, round(dur, 1)])
                    t_fallas += dur
            t_fallas = min(t_fallas, t_planificado)

            # 3) Producción: el tiempo en marcha se reduce por microparadas y menor velocidad
            t_marcha = t_planificado - t_fallas
            factor_vel = rng.uniform(0.78, 0.94)
            if turno == "C":                       # turno nocturno un poco más lento
                factor_vel -= 0.03
            producidas = int(t_marcha / 60 * VEL_IDEAL_BPH * factor_vel)
            rechazo = rng.uniform(0.008, 0.03)
            buenas = int(producidas * (1 - rechazo))
            produccion.append([fecha.date(), turno, MIN_TURNO, t_planificado, round(t_marcha, 1),
                               producidas, buenas, VEL_IDEAL_BPH])

    df_paradas = pd.DataFrame(paradas, columns=["fecha", "turno", "equipo", "tipo", "causa", "duracion_min"])
    df_prod = pd.DataFrame(produccion, columns=["fecha", "turno", "tiempo_turno_min", "tiempo_planificado_min",
                                                "tiempo_marcha_min", "botellas_producidas", "botellas_buenas",
                                                "vel_ideal_bph"])
    return df_paradas, df_prod


if __name__ == "__main__":
    carpeta = Path(__file__).parent / "datos"
    carpeta.mkdir(exist_ok=True)
    paradas, produccion = simular(np.random.default_rng(SEMILLA))
    paradas.to_csv(carpeta / "paradas.csv", index=False, encoding="utf-8")
    produccion.to_csv(carpeta / "produccion.csv", index=False, encoding="utf-8")
    print(f"Paradas: {len(paradas)} registros | Turnos: {len(produccion)}")
