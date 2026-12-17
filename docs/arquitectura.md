# Arquitectura de AHDH

## Flujo de una tarea

```mermaid
flowchart TD
    CODEX["Codex interactivo"] --> CLI["CLI de AHDH"]
    CI["CI local"] -->|"check"| CLI
    GUI["Ventana de AHDH"] --> Q["Cola y supervisor compartidos"]
    CLI --> Q
    Q --> CTX["Contexto y controles por impacto"]
    GIT["Repositorio Git · revisión fijada"] --> CTX
    CTX --> BASE["Verificar la revisión en una copia"]
    BASE -->|"check"| REPORT["Guardar resultado y salida de pruebas"]
    BASE -->|Tarea de edición| MODE{"Modo autorizado"}
    MODE -->|Local| MIMO["MiMo edita en Ollama"]
    MODE -->|Híbrido| PLAN["Codex Plus planifica con el objetivo y las rutas"]
    PLAN --> MIMO
    MODE -->|Edición cloud| REMOTE["Codex Plus recibe el código autorizado y propone cambios"]
    MIMO --> VERIFY["Verificar candidato"]
    REMOTE --> VERIFY
    VERIFY -->|"Falla en local o híbrido y quedan intentos"| RETRY["Dar el diagnóstico a MiMo y conservar el plan"]
    RETRY --> MIMO
    VERIFY -->|"Falla y se agota el límite"| REPORT
    VERIFY -->|Pasa| REVIEW["Parche y huella SHA-256 pendientes de aprobación"]
    REVIEW -->|Aprobación explícita| APPLY["Comprobar huella, revisión y archivos antes de aplicar"]
    APPLY -->|Comprobaciones correctas| GIT
    Q -.-> STATE["SQLite y artefactos · perfiles, cola, historial y métricas"]
    REPORT -.-> STATE
    REVIEW -.-> STATE
```

El supervisor usa el mismo diario para cancelar o recuperar una tarea. Los controles se ejecutan según el aislamiento configurado en el perfil.

## Componentes y ciclo de vida

Codex invoca la CLI de AHDH. La CLI y la ventana Tk comparten el núcleo local, el diario SQLite y los artefactos. La CLI ofrece diagnóstico, vista previa, cola, métricas y revisión. La ventana presenta proyectos, progreso, pruebas y parches, y permite cancelar, recuperar y aprobar tareas.

1. **Entrada y cola.** El manifiesto declara el objetivo, el repositorio, el alcance y la verificación. Si usa un perfil, AHDH resuelve sus valores al encolar. Fija el commit, los controles y el modo, y registra la decisión. Si se presenta la huella de la vista previa, el trabajador comprueba de nuevo el contenido y orden del contexto estructural antes de llamar al modelo.
2. **Contexto.** AHDH lee blobs de Git, usa el AST de Python y, cuando se configura, el compilador TypeScript instalado. Resuelve declaraciones e imports estáticos, incorpora dependencias bajo un presupuesto y distingue archivos editables de referencias. La caché SQLite se invalida por blob y analizador. La búsqueda semántica opcional usa MiMo para ampliar y ordenar candidatos Python.
3. **Selección y ejecución.** El modo local usa Ollama por HTTP en loopback. El híbrido envía el objetivo y metadatos de rutas a Codex Plus y edita con Ollama. El modo cloud requiere consentimiento explícito para enviar código seleccionado al CLI oficial. Con el modo adaptativo, un fallo local comparable puede justificar planificación híbrida si el perfil la autoriza. El supervisor serializa las tareas en Windows y limita los reintentos.
4. **Verificación.** El trabajador prepara una copia de revisión fija y verifica primero la base. Ejecuta los controles resueltos también sobre cada candidato. Después de cada control compara HEAD, índice y diff versionado. Los reintentos de edición usan el diagnóstico y conservan el plan si procede.
5. **Revisión y aplicación.** Un candidato con pruebas satisfactorias queda pendiente de aprobación con su SHA-256. Para aplicarlo, AHDH comprueba la huella, la revisión y los archivos afectados. El diario conserva eventos, tiempos, tokens, memoria observada y motivos de bloqueo. El supervisor usa un Job Object de Windows para cancelar los procesos descendientes.
6. **Límites de confianza.** El modo predeterminado ejecuta los verificadores con los permisos de la cuenta local. El perfil AppContainer opcional ejecuta verificadores Python y Node compatibles sobre una copia de solo lectura y sin capacidades de red. Un verificador Python puede importar un ZIP local fijado por SHA-256. El grupo de procesos controla el ciclo de vida de ambos modos y la copia Git separa los cambios. La política de cuota remota exige sesión Plus verificable y ausencia de créditos de pago habilitados. El [modelo de amenazas](contratos.md#modelo-de-amenazas-inicial) describe los controles y los pendientes.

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

