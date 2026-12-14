# Estado de AHDH

Fase actual: validación tecnológica e implementación por dependencias. La misión completa y sus criterios están en [requisitos](docs/requisitos.md). La cuenta activa del CLI se verificó como ChatGPT Plus el 14 de diciembre de 2026. El presupuesto adicional sigue en 0 €.

| ID | Capacidad | Estado y evidencia |
|---|---|---|
| AHDH-00 | Inventario, hardware y modelos | Diagnóstico Windows y mediciones de Fase 00. MiMo 9B y Qwen 4B disponibles. Falta completar la revisión comparativa de herramientas de la misión. |
| AHDH-01 | Arquitectura | Arquitectura de referencia en [arquitectura](docs/arquitectura.md). Ampliar contratos, escenarios y modelo de amenazas conforme se cierran decisiones de tecnología. |
| AHDH-02 | CLI, GUI y tareas | Núcleo compartido, cola persistente FIFO, aislamiento Windows de procesos, cancelación, recuperación, historial y aprobación por huella y revisión Git. Verificado en repositorios independientes. |
| AHDH-03 | Contexto | AST Python, símbolos, imports, grafo transitivo y deduplicación verificados con MiMo. Caché SQLite incremental por blob verificada con 61.324 líneas sintéticas. Pendientes referencias, recuperación semántica y cobertura representativa multilenguaje. |
| AHDH-04 | Ejecución | MiMo por Ollama y planificador oficial Codex Plus verificados desde CLI y GUI. Pendientes política adaptativa y alternativa cloud integral cuando pueda verificarse bajo el cupo incluido. |
| AHDH-05 | Verificación y observabilidad | Verificador por proyecto, reintentos acotados, tiempos, tokens y comparación CLI y GUI. Pendientes pruebas afectadas por impacto, perfiles de verificación, RAM/VRAM por tarea y métricas de calidad y regresión. |
| AHDH-06 | Comparación pareada | Cerrada para el piloto. 32/32 parches verificados al primer intento, dos tareas y cuatro pares por cada combinación de tarea y residencia de MiMo. Diferencia mediana híbrido menos local 6,94 s en frío y 7,09 s cargado. Los resultados detallados están en los artefactos comparacion-modos.md y benchmark-modos*.jsonl del chat. |
| AHDH-07 | Producto y entrega | Pendiente. Registro de proyectos, configuración, explicaciones de enrutamiento, pruebas integrales, instalación, operación, mantenimiento y actualización. |

La Definición de Terminado sigue abierta. El benchmark pareado inicial sirve para validar condiciones y medir tareas pequeñas. El corpus representativo y la comparación contra un flujo convencional serán trabajos separados.

## Siguiente unidad

Evaluar fragmentos de solo lectura para recuperar dependencias grandes dentro del presupuesto y añadir registro de proyectos y configuración con CLI y GUI. El siguiente paso del enrutamiento será usar historial de verificación y permiso explícito para seleccionar el planificador.

## Checkpoints

- `ace10df`: flujo integrado y requisitos, ejecución de los benchmarks pareados.
- Índice incremental: 461,2 ms en el primer índice, 97,6 ms en caliente frente a 449,1 ms sin caché, 134,0 ms al cambiar un blob. Las tres pruebas de caché y el recorrido de contexto con MiMo desde CLI y GUI pasaron. El benchmark registró 121 aciertos de caché y un blob reanalizado tras el cambio.

- Recuperación Django 5.2, commit `f38c858cdb3cb15fc47d1cde5ead505d30f01f6b`, 159 040 líneas Python bajo `django/`. La búsqueda literal incluyó 3 de 6 referencias esperadas. La selección estructural entregó 4 de 6 y la nueva instrumentación identificó las dos dependencias restantes como omitidas por tamaño. La muestra consta de tres consultas con referencias inspeccionadas. Evidencias en `recuperacion-django.json` y `recuperacion-django-omisiones.json` del chat. Reproducción con `py -3.12 -m benchmarks.benchmark_recuperacion REPO SALIDA.json`.

- Fragmentos de solo lectura sobre Django. Las tres consultas recuperaron 6 de 6 referencias, frente a 4 de 6 antes. Se verificaron los rangos y hashes en recuperacion-django-trazable.json. El caso real cubre imports estáticos con nombres explícitos. Quedan la recuperación de referencias más allá de imports, búsqueda semántica y cobertura multilenguaje.

- Registro de proyectos local en SQLite, compartido por CLI y GUI. Verificados el guardado en GUI, la consulta y el encolado en CLI, la persistencia, la actualización explícita y el consentimiento para Codex. Las seis pruebas automatizadas pasaron. Quedan el enrutamiento adaptativo y la validación integral de producto.

- Enrutamiento por historial disponible en perfiles `auto`. La decisión se fija al encolar y se conserva al recuperar. Verificados inicio local, escalamiento con consentimiento tras fallo comparable, exclusión de tareas distintas y bloqueo de escalamiento cuando el híbrido también falló. Siete pruebas automatizadas. Este avance valida la decisión con un diario de prueba. Quedan la validación con inferencia real del flujo adaptativo, la recuperación semántica y la validación integral del producto.

- Enrutamiento probado con MiMo y Codex Plus reales. Un fallo controlado en el verificador de la primera edición produjo `verification_failed`. El siguiente envío, con el mismo commit y tarea, recuperó esa evidencia y eligió Codex con consentimiento. MiMo pasó la verificación funcional y dejó el parche en revisión. La prueba verifica el flujo, no una mejora de calidad atribuible al modo híbrido. Evidencia: validacion-ruta-adaptativa.json.
- Distribución Windows reproducible desde Git con lanzador, guía y SHA-256. El ZIP del commit `0bb0b4399d42` se extrajo en una ruta con espacios. Se verificaron la huella, la CLI desde otro directorio y el arranque de Tk con el mismo estado externo. Quedan la validación integral y los requisitos de recuperación y capacidades pendientes.

- Búsqueda semántica local exploratoria con MiMo, con catálogo acotado, clasificación estructurada y evidencia de revisión/modelo. Los dos modelos disponibles devolvieron 501 en /api/embed, por lo que la implementación reutiliza la generación de MiMo para clasificar candidatos. En el corpus pequeño, recuperó primero las referencias de las tres consultas en español sobre código en inglés. Quedan la evaluación de cobertura en corpus grandes, las búsquedas vectoriales y la incorporación automática al contexto de edición.

- Recuperación semántica integrada en la edición mediante `semantic_scope`, con archivos de solo lectura, deduplicación y presupuesto común. Ocho pruebas automatizadas pasaron. En el recorrido real por CLI, MiMo añadió `dispatch.py` como referencia, editó `quote.py` y dejó el parche verificado en revisión con el repositorio limpio. Evidencia: validacion-contexto-semantico.json. Quedan la prueba de este recorrido desde GUI y la cobertura semántica en un corpus grande.

- Verificado el flujo de edición semántica desde Tk. Se ejecutó el botón Ejecutar con el manifiesto, se comprobó el evento semántico y la referencia de solo lectura y se vio el parche verificado pendiente de aprobación. El repositorio quedó limpio. Evidencia: validacion-contexto-semantico-gui-final.json.
- Línea base semántica en Django 5.2 (737 archivos candidatos). MiMo recuperó 1 de 6 referencias entre sus tres primeros resultados. La primera llamada tardó 12,73 s y las siguientes entre 1,39 y 2,13 s. La entrada a MiMo se limita a doce archivos ordenados por coincidencias en su ruta. Queda mejorar la selección de candidatos y repetir las mismas consultas. Evidencia: benchmark-semantico-django.json. Reproducción con `py -3.12 -m benchmarks.benchmark_semantico REPO SALIDA.json --endpoint http://127.0.0.1:21458` con Ollama local y MiMo disponibles.

- Selección semántica por rutas, símbolos y documentación del AST, reutilizando la caché por blob. Para ámbitos grandes, MiMo amplía la consulta y clasifica el catálogo de hasta doce archivos con el mismo tamaño de contexto en ambas llamadas. En las mismas seis consultas de Django, el resultado pasó de 1 a 5 referencias entre las tres primeras. La referencia de conexión de bases de datos quedó fuera del catálogo. Primera consulta en 12,50 s; consultas siguientes entre 1,68 y 3,59 s, con 734 aciertos de caché por consulta. Nueve pruebas automatizadas y una ejecución real de edición desde GUI pasaron. Evidencias: benchmark-semantico-django-indice.json y validacion-contexto-semantico-gui-indice.json. Quedan la ampliación a otros lenguajes y el cómputo de los tokens de búsqueda en el resumen de métricas por tarea.

- Métricas por tarea ampliadas a la recuperación semántica. En una ejecución real de GUI, la búsqueda registró 286/7 tokens y la edición 189/29, con 475/36 totales, cero reintentos y verificación satisfactoria. El detalle se comprobó también con la CLI. Diez pruebas automatizadas pasaron, incluida la combinación de conteo parcial de búsqueda y un reintento de edición. Evidencia: validacion-metricas-busqueda.json. Quedan la cobertura multilenguaje y el registro de consumos parciales si la recuperación termina por error o cancelación antes de emitir su evento.

- Diario de recuperación semántica con un evento al iniciar cada petición y otro al recibir sus tokens. Se conservan respuestas completas y las peticiones sin respuesta aparecen como conteo parcial. Once pruebas automatizadas pasaron, incluida la reconstrucción de una cancelación entre las dos peticiones a partir de un diario de prueba. En una ejecución real de GUI con MiMo se comprobó la secuencia completa y la lectura de métricas desde CLI. Evidencia: validacion-diario-busqueda.json. Una petición interrumpida antes de que Ollama envíe su respuesta carece de conteo verificable.
