# AHDH · Diseño de referencia de la Fase 00
14 de diciembre de 2026 · Windows nativo · CLI y GUI · Presupuesto adicional de API de 0 €

## Arquitectura

Una aplicación de escritorio y una CLI comparten el mismo núcleo local, el mismo historial y los mismos contratos de ejecución. La CLI permite invocar y reproducir tareas sin abrir la GUI. La GUI presenta selección de proyecto, contexto utilizado, eventos, progreso, revisión de diffs, aprobación y resultados de pruebas. Un núcleo único controla el ciclo de vida y arbitra el acceso a Git, Ollama y la cuenta de Codex.

1. **Entrada y estado.** Cada tarea referencia un repositorio, una revisión Git, el objetivo, los criterios de aceptación y la política del proyecto. El núcleo persiste estado y decisiones en SQLite y guarda artefactos por hash. Los contratos entre componentes y las migraciones de estado llevan versión. Un diario de eventos permite reanudar y auditar una ejecución.
2. **Contexto.** Un índice local incremental mantiene rutas, símbolos, dependencias y referencias a fragmentos. Cada elemento se identifica por revisión, ruta y rango o hash de contenido. La selección combina rutas explícitas, búsquedas con ripgrep y vecinos del grafo. Expande bajo demanda, elimina duplicados y registra el motivo, procedencia y presupuesto de cada fragmento. Se reenvían únicamente los cambios pertinentes al continuar una sesión. Los planes apuntan a referencias del contexto y el ejecutor recibe solo los fragmentos necesarios para su edición. SQLite con búsqueda textual y analizadores por lenguaje son candidatos de partida. Graphify, mapas de Aider y un índice semántico compiten contra esa base con métricas de recuperación, tiempo y RAM.
3. **Enrutamiento.** Una política escoge el siguiente paso según el tipo de tarea, tamaño del contexto, recursos disponibles, resultados previos y permiso para enviar contenido a la nube. El flujo puede usar edición local directa, planificación Codex con ejecución local o intervención del usuario. La planificación y la edición son pasos de la tarea, sin agentes residentes ni identidad fija. Una cola serializa la GPU y un presupuesto limita los reintentos.
4. **Adaptadores.** Ollama por HTTP en loopback para inferencia local. Git y comandos de verificación para operaciones deterministas. Codex App Server por stdio para un cliente local con sesión y aprobaciones, con el CLI como alternativa para tareas puntuales. Los adaptadores declaran capacidades, disponibilidad y límites. Evaluar Aider como ejecutor intercambiable si aporta valor. Alojar un servicio comercial o multiusuario exigiría una integración autorizada para ese caso de uso.
5. **Ejecución y revisión.** Un trabajo toma una copia aislada de la revisión original, recibe un plan con alcance, propone cambios y valida rutas, contexto base y formato del parche antes de aplicarlo. Se verifica compilación, análisis estático y pruebas de impacto. Un resultado fallido conserva el diff y los diagnósticos. La aplicación final comprueba que la revisión de destino siga siendo compatible y pasa por revisión del usuario. Cada intento registra entrada, capacidades, salida y resultado.
6. **Aislamiento y presupuesto.** Permisos explícitos de lectura, escritura, red y comandos por proyecto. Exclusiones para secretos, binarios y artefactos de compilación. Si una tarea requiere nube, la interfaz muestra el alcance del contenido y el proveedor. Sin claves API ni compra o reposición automática de créditos. Si no puede garantizarse el alcance del cupo incluido, el trabajo continúa en local o queda pendiente de una decisión. Los flujos remotos, los conectores y la lectura de repositorios toman la política de permisos del proyecto.
7. **Observabilidad.** Por tarea y adaptador se guardan revisión, hashes, modelo, parámetros, tokens cuando estén disponibles, latencia, memoria, errores, resultado de pruebas, reintentos y retrabajo. Se registran cancelaciones y límites de cuota. Bloqueos por repositorio y comprobaciones de revisión evitan aplicar un resultado obsoleto o mezclar dos escrituras. La GUI y CLI pueden cancelar y recuperar tareas desde el último evento confirmado.

### Contratos mínimos

| Contrato | Campos principales |
|---|---|
| Tarea | ID, repositorio, revisión, objetivo, criterios, política y plazo |
| Selección de contexto | ID, fuente, rango, hash, presupuesto, contenido autorizado |
| Plan y edición | ID de tarea, base Git, archivos permitidos, acciones y pruebas esperadas |
| Resultado | Estado, patch, eventos, pruebas, métricas y causa de bloqueo |

## Validación antes de adoptar componentes

- El repositorio de evaluación es independiente. Versionar casos, prompts, diffs de referencia y pruebas. Para cada caso, fijar revisión, digest del modelo, cuantización, configuración, seed y aplicaciones concurrentes. Registrar también fallos y tiempos de espera. Aumentar a tres o más repeticiones por condición y distinguir arranque frío de operación con el modelo ya cargado.
- Medir recuperación selectiva frente a búsqueda textual con archivos de referencia y casos multilingües. Registrar cobertura de archivos pertinentes, tokens aportados y latencia incremental. Incluir un repositorio público o sintético representativo de más de 60.000 líneas antes de extrapolar.
- Comparar local, nube e híbrido en los mismos casos y revisiones. Evaluar cambios correctos, pruebas, tamaño y alcance del diff, tiempo, tokens observables, retrabajo y escalamiento. Incluir ediciones de varios archivos y errores que exijan recuperación.
- Verificar autenticación, permisos nativos, cancelación, recuperación de estado, agotamiento de cuota y concurrencia antes de adoptar el adaptador Codex. Ejecutar el mismo trabajo desde CLI y GUI como prueba de equivalencia.
- La ruta de producción propuesta es `C:\dev\AHDH`. El usuario confirmó la ruta antes de iniciar la implementación. El diseño mantiene abiertas las bibliotecas de interfaz y los adaptadores hasta contar con resultados comparables.

