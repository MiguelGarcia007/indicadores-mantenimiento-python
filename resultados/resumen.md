# Resultados (04/05/2026 – 02/06/2026, datos simulados)

## OEE del periodo
|  | Disponibilidad | Rendimiento | Calidad | OEE |
|---|---|---|---|---|
| Línea | 94.3% | 84.9% | 98.2% | 78.6% |

## OEE por turno
| turno | Disponibilidad | Rendimiento | Calidad | OEE |
|---|---|---|---|---|
| A | 92.9% | 85.5% | 98.2% | 78.0% |
| B | 95.4% | 86.6% | 98.3% | 81.2% |
| C | 94.6% | 82.5% | 98.2% | 76.6% |

## MTBF y MTTR por equipo
| equipo | fallas | MTBF_h | MTTR_min |
|---|---|---|---|
| Etiquetadora | 31 | 20.4 | 18.3 |
| Transportador | 27 | 23.4 | 10.9 |
| Llenadora | 26 | 24.3 | 29.0 |
| Paletizadora | 13 | 48.6 | 36.6 |
| Tapadora | 10 | 63.1 | 19.0 |

## Pareto: causas que suman el 80 % del tiempo perdido por fallas
| motivo | horas | acumulado_% |
|---|---|---|
| Paletizadora: Falla de sensor de presencia | 5.9 | 15 % |
| Llenadora: Nivel de llenado fuera de rango | 5.4 | 30 % |
| Etiquetadora: Sensor de etiqueta sucio | 4.2 | 41 % |
| Llenadora: Atasco en estrella de entrada | 4.2 | 52 % |
| Transportador: Botellas caídas en curva | 3.4 | 61 % |
| Etiquetadora: Rollo mal tensado | 3.1 | 69 % |
| Llenadora: Válvula de llenado con fuga | 3.0 | 77 % |
| Etiquetadora: Falta de pegamento | 2.1 | 82 % |

## Conclusiones automáticas
- OEE promedio de **78.6%**, frente a la referencia de clase mundial del 85 %.
- El factor más débil es **Rendimiento** (84.9%): es donde más se puede ganar.
- **8 de 14** causas explican el 80 % del tiempo de fallas. Conviene atacarlas primero.
- El equipo con menor MTBF es **Etiquetadora** (20.4 h entre fallas).
- El turno con menor OEE es **C** (76.6%).
- Paradas planificadas: Cambio de formato 22 h, Limpieza CIP 18 h, Mantenimiento preventivo 10 h.
