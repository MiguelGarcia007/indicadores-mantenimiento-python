"""
Calcula indicadores de mantenimiento y producción de la línea de embotellado:

  OEE  = Disponibilidad × Rendimiento × Calidad
         Disponibilidad = tiempo en marcha / tiempo planificado
         Rendimiento    = botellas producidas / (tiempo en marcha × velocidad ideal)
         Calidad        = botellas buenas / botellas producidas
  MTBF = tiempo de operación / número de fallas      (tiempo medio entre fallas)
  MTTR = tiempo total de reparación / número de fallas (tiempo medio de reparación)
  Pareto de fallas: qué causas explican el 80 % del tiempo perdido.

Lee datos/paradas.csv y datos/produccion.csv. Escribe gráficas y un resumen en resultados/.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).parent
DATOS, RES = BASE / "datos", BASE / "resultados"
META_OEE = 0.85  # referencia de "clase mundial"
AZUL, NARANJA, GRIS, VERDE = "#2f6fae", "#e07b39", "#8a8f98", "#3a9d5d"


def oee(df: pd.DataFrame) -> pd.Series:
    """OEE y sus tres factores a partir de sumas, sirve para un turno, un día o todo el periodo."""
    plan, marcha = df["tiempo_planificado_min"].sum(), df["tiempo_marcha_min"].sum()
    prod, buenas = df["botellas_producidas"].sum(), df["botellas_buenas"].sum()
    ideal = (df["tiempo_marcha_min"] / 60 * df["vel_ideal_bph"]).sum()
    d, r, c = marcha / plan, prod / ideal, buenas / prod
    return pd.Series({"Disponibilidad": d, "Rendimiento": r, "Calidad": c, "OEE": d * r * c})


def mtbf_mttr(paradas: pd.DataFrame, horas_operacion: float) -> pd.DataFrame:
    fallas = paradas[paradas["tipo"] == "Falla"]
    t = fallas.groupby("equipo")["duracion_min"].agg(fallas="count", reparacion_min="sum")
    t["MTBF_h"] = horas_operacion / t["fallas"]
    t["MTTR_min"] = t["reparacion_min"] / t["fallas"]
    return t.sort_values("MTBF_h")


def pareto(paradas: pd.DataFrame) -> pd.DataFrame:
    fallas = paradas[paradas["tipo"] == "Falla"].copy()
    fallas["motivo"] = fallas["equipo"] + ": " + fallas["causa"]
    p = fallas.groupby("motivo")["duracion_min"].sum().sort_values(ascending=False).to_frame("minutos")
    p["acumulado_%"] = p["minutos"].cumsum() / p["minutos"].sum() * 100
    return p


# ---------------------------------------------------------------- gráficas
def graf_oee_diario(diario: pd.DataFrame, oee_total: float) -> None:
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(diario.index, diario["OEE"] * 100, marker="o", color=AZUL, label="OEE diario")
    ax.axhline(META_OEE * 100, color=VERDE, ls="--", label="Clase mundial (85 %)")
    ax.axhline(oee_total * 100, color=NARANJA, ls=":", label=f"OEE del periodo ({oee_total:.1%})")
    ax.set(title="OEE diario de la línea de embotellado", ylabel="OEE (%)", ylim=(50, 100))
    ax.legend(loc="lower left"); ax.grid(alpha=.3); fig.autofmt_xdate()
    fig.tight_layout(); fig.savefig(RES / "oee_diario.png", dpi=150); plt.close(fig)


def graf_factores_turno(por_turno: pd.DataFrame) -> None:
    ax = (por_turno * 100).T.plot(kind="bar", figsize=(9, 4.2), color=[AZUL, NARANJA, GRIS], rot=0, width=.75)
    ax.set(title="Factores del OEE por turno", ylabel="%", ylim=(50, 105))
    ax.legend(title="Turno"); ax.grid(axis="y", alpha=.3)
    for c in ax.containers:
        ax.bar_label(c, fmt="%.1f", fontsize=7)
    ax.figure.tight_layout(); ax.figure.savefig(RES / "factores_por_turno.png", dpi=150); plt.close(ax.figure)


def graf_pareto(p: pd.DataFrame) -> None:
    top = p.head(10)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(range(len(top)), top["minutos"] / 60, color=AZUL)
    ax.set_xticks(range(len(top)), top.index, rotation=40, ha="right", fontsize=8)
    ax.set(ylabel="Horas de parada", title="Pareto de fallas (top 10 por tiempo perdido)")
    ax2 = ax.twinx()
    ax2.plot(range(len(top)), top["acumulado_%"], color=NARANJA, marker="o")
    ax2.axhline(80, color=GRIS, ls="--"); ax2.set(ylim=(0, 105), ylabel="% acumulado")
    fig.tight_layout(); fig.savefig(RES / "pareto_fallas.png", dpi=150); plt.close(fig)


def graf_mtbf_mttr(t: pd.DataFrame) -> None:
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
    a1.barh(t.index, t["MTBF_h"], color=AZUL); a1.set(title="MTBF (más alto = mejor)", xlabel="horas")
    t2 = t.sort_values("MTTR_min")
    a2.barh(t2.index, t2["MTTR_min"], color=NARANJA); a2.set(title="MTTR (más bajo = mejor)", xlabel="minutos")
    for a in (a1, a2):
        a.grid(axis="x", alpha=.3)
    fig.tight_layout(); fig.savefig(RES / "mtbf_mttr.png", dpi=150); plt.close(fig)


# ---------------------------------------------------------------- reporte
def tabla_md(df: pd.DataFrame, fmt: dict) -> str:
    cols = [df.index.name or ""] + list(df.columns)
    filas = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for idx, row in df.iterrows():
        filas.append("| " + " | ".join([str(idx)] + [fmt.get(c, "{}").format(v) for c, v in row.items()]) + " |")
    return "\n".join(filas)


def main() -> None:
    RES.mkdir(exist_ok=True)
    paradas = pd.read_csv(DATOS / "paradas.csv", parse_dates=["fecha"])
    prod = pd.read_csv(DATOS / "produccion.csv", parse_dates=["fecha"])

    total = oee(prod)
    diario = prod.groupby("fecha").apply(oee, include_groups=False)
    por_turno = prod.groupby("turno").apply(oee, include_groups=False)
    horas_op = prod["tiempo_marcha_min"].sum() / 60
    equipos = mtbf_mttr(paradas, horas_op)
    p = pareto(paradas)

    graf_oee_diario(diario, total["OEE"]); graf_factores_turno(por_turno); graf_pareto(p); graf_mtbf_mttr(equipos)

    n80 = int((p["acumulado_%"] < 80).sum()) + 1
    peor = equipos.index[0]
    factor_debil = total.drop("OEE").idxmin()
    plan = paradas[paradas["tipo"] == "Planificada"].groupby("causa")["duracion_min"].sum() / 60
    pct = "{:.1%}"

    resumen = f"""# Resultados ({prod['fecha'].min():%d/%m/%Y} – {prod['fecha'].max():%d/%m/%Y}, datos simulados)

## OEE del periodo
{tabla_md(total.to_frame('Valor').T.rename(index={'Valor': 'Línea'}), {k: pct for k in total.index})}

## OEE por turno
{tabla_md(por_turno, {k: pct for k in por_turno.columns})}

## MTBF y MTTR por equipo
{tabla_md(equipos[['fallas', 'MTBF_h', 'MTTR_min']].round(1), {'fallas': '{:.0f}', 'MTBF_h': '{:.1f}', 'MTTR_min': '{:.1f}'})}

## Pareto: causas que suman el 80 % del tiempo perdido por fallas
{tabla_md(p.head(n80).assign(horas=lambda d: d['minutos'] / 60)[['horas', 'acumulado_%']], {'horas': '{:.1f}', 'acumulado_%': '{:.0f} %'})}

## Conclusiones automáticas
- OEE promedio de **{total['OEE']:.1%}**, frente a la referencia de clase mundial del 85 %.
- El factor más débil es **{factor_debil}** ({total[factor_debil]:.1%}): es donde más se puede ganar.
- **{n80} de {len(p)}** causas explican el 80 % del tiempo de fallas. Conviene atacarlas primero.
- El equipo con menor MTBF es **{peor}** ({equipos.loc[peor, 'MTBF_h']:.1f} h entre fallas).
- El turno con menor OEE es **{por_turno['OEE'].idxmin()}** ({por_turno['OEE'].min():.1%}).
- Paradas planificadas: {', '.join(f'{c} {h:.0f} h' for c, h in plan.sort_values(ascending=False).items())}.
"""
    (RES / "resumen.md").write_text(resumen, encoding="utf-8")
    equipos.round(2).to_csv(RES / "mtbf_mttr.csv", encoding="utf-8")
    p.round(1).to_csv(RES / "pareto_fallas.csv", encoding="utf-8")
    print(resumen)


if __name__ == "__main__":
    main()
