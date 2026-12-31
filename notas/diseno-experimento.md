# Diseño del estudio ex post (borrador, antes del cierre)

**Pregunta.** ¿Cambian tarifas, oferta y calidad por la fusión Viva–Volaris y sus condiciones?

**Unidad.** Ruta (par de aeropuertos) por semana para tarifas; por mes para pasajeros y vuelos.

| Grupo | Definición | Por qué |
|---|---|---|
| Tratadas | Vuelan ambas, sin otro rival identificado | Pierden al único competidor |
| Tratadas con rival | Vuelan ambas y otra aerolínea | Efecto esperado menor |
| Tratadas a EE. UU. | Coinciden ambas en rutas México–EE. UU. | El T-100 da pasajeros por aerolínea: la exposición se mide con cuotas, no con presencia |
| Rival potencial | Vuela solo una de las dos | En Brasil y EE. UU. también subieron las tarifas |
| Control | Ninguna de las dos (son pocas; sumar rutas México–EE. UU.) | Puede contaminarse si los rivales siguen el precio |

**Rutas a EE. UU., aparte.** Tienen otros rivales, otra demanda y otro rezago de datos. Se estiman por separado y no se mezclan con las nacionales.

**Fechas por separado.** Notificación (19 dic 2025), resolución, aceptación y cierre. La oferta puede ajustarse antes del cierre.

**Estimación.** Estudio de evento con efectos fijos de ruta y de periodo por región; exposición continua (cambio simulado en concentración) además del grupo. Reportar con y sin tendencias por ruta: en tres fusiones de EE. UU. esa decisión invierte el resultado (arXiv 2503.15785).

**Lo que ya sabemos** (`notebooks/08_experimento`): con datos públicos no se vería un alza como la de otras fusiones; el tamaño mínimo visible cambia mucho según el método, y las cifras están en el notebook. Los grupos no venían en paralelo y casi todas las rutas no tratadas tienen a Viva o a Volaris.

**Periodo base.** 2024 y 2025. El año 2026 es posterior a la notificación y sirve para medir anticipación. Controlar por turbosina, que se encareció a fines de 2026.

**Errores agrupados por aeropuerto.** Las rutas de control comparten el AICM y sus choques.

**El AICM está casi lleno** (`notebooks/13_operacion`). La AFAC lo declara saturado de 7:00 a 22:59 y opera cerca de su máximo de 46 operaciones por hora (DOF, 7 may 2026), así que ahí la oferta puede crecer poco y un rival nuevo tendría poco espacio. Sus rutas reaccionan distinto a un choque de demanda: estimar con y sin AICM, controlar por el aumento de 44 a 46 de 2026, y agregar controles fuera de él.

**Calidad y costos.** Puntualidad por aerolínea en el AICM, solo hasta junio de 2025; combustible y margen de Volaris, anual. Son línea base, no alcanzan para medir el efecto.

**Explicaciones alternativas que el estudio debe considerar.** Eficiencias; qué habría pasado sin la fusión, incluida la salida de una aerolínea; autobús como sustituto; entrada de rivales; y si las tarifas bajan. El método se fija antes y se reporta cualquiera que sea el resultado.

**Dos efectos distintos.** Las condiciones empiezan con la fusión, así que se mide el efecto conjunto. Separarlos exige variación entre rutas en qué condición aplica.

**Pendiente.** Tamaño de muestra con tarifas reales; registro previo (OSF); los pasajeros por aerolínea y ruta doméstica, que no son públicos.

**Fuentes.** Notificación y condiciones: CNA, nota técnica del expediente CNT-181-2025 y comunicado CNA-022-2026. Rival potencial: evaluación de Gol–Webjet en Brasil (CentroCompetencia) y estudios de EE. UU. en GAO-26-107740; ambos en `notas/mejores-practicas.md`. Turbosina: promedio mensual del IMT (`notebooks/13_operacion`); precio semanal por aeropuerto, ASA. Pasajeros y puntualidad: AFAC. Rutas a EE. UU.: T-100. Costos: informes de Volaris ante la SEC. Capacidad del AICM: DOF, 7 de mayo de 2026.
