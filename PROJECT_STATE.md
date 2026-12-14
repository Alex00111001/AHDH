# Estado de AHDH

Fase actual: validación tecnológica e implementación por dependencias. La misión completa y sus criterios están en [requisitos](docs/requisitos.md). La cuenta activa del CLI se verificó como ChatGPT Plus el 14 de diciembre de 2026. El presupuesto adicional sigue en 0 €.

| ID | Capacidad | Estado y evidencia |
|---|---|---|
| AHDH-00 | Inventario, hardware y modelos | Diagnóstico Windows y mediciones de Fase 00. MiMo 9B y Qwen 4B disponibles. Falta completar la revisión comparativa de herramientas de la misión. |
| AHDH-01 | Arquitectura | Arquitectura de referencia en [arquitectura](docs/arquitectura.md). Ampliar contratos, escenarios y modelo de amenazas conforme se cierran decisiones de tecnología. |
| AHDH-02 | CLI, GUI y tareas | Núcleo compartido, cola persistente FIFO, aislamiento Windows de procesos, cancelación, recuperación, historial y aprobación por huella y revisión Git. Verificado en repositorios independientes. |
| AHDH-03 | Contexto | AST Python, símbolos, imports, grafo transitivo y deduplicación verificados con MiMo. Pendientes índice incremental, referencias, búsqueda semántica y corpus representativo de más de 60.000 líneas. |
| AHDH-04 | Ejecución | MiMo por Ollama y planificador oficial Codex Plus verificados desde CLI y GUI. Pendientes política adaptativa y alternativa cloud integral cuando pueda verificarse bajo el cupo incluido. |
| AHDH-05 | Verificación y observabilidad | Verificador por proyecto, reintentos acotados, tiempos, tokens y comparación CLI y GUI. Pendientes pruebas afectadas por impacto, perfiles de verificación, RAM/VRAM por tarea y métricas de calidad y regresión. |
| AHDH-06 | Comparación pareada | En curso. Dos tareas sintéticas y tres rondas por temperatura y modo, con Git fijo y residencia de MiMo comprobada. |
| AHDH-07 | Producto y entrega | Pendiente. Registro de proyectos, configuración, explicaciones de enrutamiento, pruebas integrales, instalación, operación, mantenimiento y actualización. |

La Definición de Terminado sigue abierta. El benchmark pareado inicial sirve para validar condiciones y medir tareas pequeñas. El corpus representativo y la comparación contra un flujo convencional serán trabajos separados.

## Siguiente unidad

Cerrar AHDH-06 con resultados verificables y continuar con la evaluación de herramientas y el índice incremental. Priorizar una caché de análisis por blob compatible con el extractor AST existente y el mínimo de dependencias externas.
