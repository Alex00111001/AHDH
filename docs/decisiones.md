# Decisiones técnicas y evaluación de herramientas

14 de diciembre de 2026. **Verificado** indica prueba directa en este equipo. **Documentado** indica evidencia primaria del proyecto. Las versiones y licencias detalladas de un componente opcional se fijarán al adoptarlo.

| Herramienta | Evidencia y decisión |
|---|---|
| Ollama | **Verificado** en Windows nativo con RTX 5060 Laptop y MiMo 9B. HTTP por loopback, métricas del servidor, capacidad de carga/descarga y modo sin cloud. Se conserva como adaptador local. [API y operación](https://docs.ollama.com/faq) |
| Codex CLI | **Verificado** con sesión Plus y modo no interactivo. La planificación usa las capacidades oficiales y el cupo incluido. La inferencia se realiza en el servicio de OpenAI. [Modo no interactivo](https://learn.chatgpt.com/docs/non-interactive-mode) |
| Aider y RepoMap | **Documentado**. Aider se publica bajo Apache 2.0 y ofrece edición y un mapa de símbolos con Tree-sitter y presupuesto configurable. Es candidato para comparar recuperación o formato de edición. Sus adaptadores de modelos se evalúan conforme a su autenticación oficial. [Repositorio](https://github.com/Aider-AI/aider) · [RepoMap](https://aider.chat/docs/repomap.html) |
| Graphify | **Documentado**. El proyecto original describe un analizador estructural local y la variante instalable `graphifyy`. Es comparador para recuperación de código y documentos. Su instalación y ejecución nativa siguen pendientes. [Repositorio original](https://github.com/graphify-labs/graphify) |
| OpenCode y Continue | **Documentado**. OpenCode se publica con licencia MIT y es candidato a comparador. Continue 2.0.0 es la edición final del repositorio archivado, bajo Apache 2.0. Su mantenimiento limita su adopción como dependencia nueva. AHDH conserva el control del diario y de la aprobación. Las rutas de autenticación y compatibilidad se comprobarán antes de usarlos con una suscripción. [OpenCode](https://github.com/anomalyco/opencode) · [Continue](https://github.com/continuedev/continue) |
| Tree-sitter y LSP | **Documentado**. Tree-sitter aporta extracción sintáctica multilenguaje. LSP normaliza definiciones y referencias mediante servidores por lenguaje. El AST nativo de Python sigue siendo la referencia verificada. Se medirá la cobertura adicional y el coste de cada opción en el corpus. [Tree-sitter](https://github.com/tree-sitter/tree-sitter) · [LSP](https://microsoft.github.io/language-server-protocol/) |
| ripgrep | **Verificado** como búsqueda literal y base de comparación. Está disponible en el entorno de este chat. Su uso como dependencia de distribución requiere detección propia o una alternativa integrada. [Repositorio original](https://github.com/BurntSushi/ripgrep) |
| SQLite y Qdrant | SQLite está **verificado** como almacenamiento del diario local sin servicio residente. FTS5 documenta búsqueda textual con BM25. Qdrant se publica bajo Apache 2.0 e incorpora búsqueda vectorial. Su despliegue añade un componente operativo. Se compararán recuperación léxica y semántica en el mismo corpus antes de incorporar un servidor. [FTS5](https://www.sqlite.org/fts5.html) · [Qdrant](https://github.com/qdrant/qdrant) |
| LiteLLM y LangGraph | **Documentado**. LiteLLM normaliza proveedores bajo contratos de API propios. LangGraph ofrece orquestación persistente bajo MIT. LiteLLM también documenta funciones con licencia comercial. El flujo existente cubre los dos proveedores elegidos y su estado en SQLite. Incorporar estas dependencias se justifica si una capacidad medida supera los adaptadores actuales. [LiteLLM](https://github.com/BerriAI/litellm) · [LangGraph](https://github.com/langchain-ai/langgraph) |
| Git, verificadores e integración continua | **Verificado** en Windows con copias aisladas y worktrees de intento. Los ejecutables de prueba son declarados por proyecto. Linters como Ruff se evaluarán junto con pruebas de impacto para un perfil Python reproducible. [Git Worktrees](https://git-scm.com/docs/git-worktree) · [Ruff](https://github.com/astral-sh/ruff) |

## ADR 001 · Adaptadores local y cloud

AHDH usa Ollama local y Codex CLI autenticado con Plus. El planificador recibe objetivo y mapa de rutas, y los fragmentos se envían a MiMo. La cuenta y sus límites se verifican antes de planificar. La API facturable queda fuera de las rutas activas. La planificación es opcional, lo que permite comparar su aportación y trabajar durante límites de cuota.

## ADR 002 · Persistencia e índice incremental

SQLite permanece como almacenamiento local y Git como identidad inmutable del trabajo. El análisis estructural se almacena por identidad del blob y del analizador. TypeScript también distingue extensiones y registra la huella del compilador. La resolución de rutas e imports relativos seguirá ligada a cada revisión. La caché puede reconstruirse a partir de Git y guardará metadatos de análisis. El cálculo de selección conservará trazabilidad hasta el archivo comprometido.

## ADR 003 · Aislamiento y revisión

Cada tarea conserva el commit, la selección y la verificación. Los parches se revisan y aprueban por huella y se aplican contra la revisión esperada. La cola, el grupo de procesos Windows y la verificación del árbol protegen concurrencia y cancelación. Las políticas de acceso, amenazas de verificadores y sanitización de contenido forman parte de la siguiente evaluación integral.

## Comparación pendiente con Aider

RepoMap ordena archivos y símbolos mediante un grafo de dependencias y ajusta la selección a un presupuesto de contexto. Puede evaluarse por separado de la edición. Medir su recuperación sobre las mismas consultas y revisiones que el índice de AHDH, con referencias esperadas, cobertura entre los tres primeros resultados y volumen del mapa. [RepoMap](https://aider.chat/docs/repomap.html)

La salida de `--show-repo-map` sin consulta sirve como referencia de cobertura general. En un clon desechable y con un presupuesto `--map-tokens` registrado, exportar el mapa y pasarlo a `benchmarks.benchmark_semantico --structural-only --repo-map MAPA.txt`. El informe cuenta archivos versionados y referencias cubiertas en todo el mapa. Para comparar los tres primeros resultados por consulta hace falta una ejecución de Aider condicionada por cada consulta. [Opciones oficiales](https://aider.chat/docs/config/options.html#--show-repo-map)

Para comparar la edición completa, ejecutar Aider por lote con MiMo mediante `ollama_chat/` y AHDH en modo local. Usar copias desechables independientes de la misma revisión de evaluación, el mismo objetivo, archivos editables, referencias y verificadores. Desactivar los commits automáticos de Aider y registrar el diff de cada copia. Alternar el orden, separar las repeticiones en frío y caliente, registrar el contexto efectivo y medir duración, tokens disponibles y parches que pasan al primer intento. [Ollama](https://aider.chat/docs/llms/ollama.html) · [Ejecución por lote](https://aider.chat/docs/scripting.html)

Comprobación del 16 de diciembre de 2026. Aider no estaba disponible en PATH ni como paquete de Python 3.12. La consulta a Ollama en el puerto local 11434 devolvió conexión rechazada. La compatibilidad con MiMo y los resultados de ambos ensayos siguen pendientes de ejecución.

## Confinamiento de verificadores en Windows

Windows 11 Pro, compilación 26300. La consulta de solo lectura `Get-CimInstance Win32_OptionalFeature -Filter "Name='Containers-DisposableClientVM'"` devolvió `InstallState=2`, que indica Windows Sandbox deshabilitado. Tampoco se encontró `wsb.exe` ni Docker en PATH. La consulta de WSL informó que el subsistema no está instalado. [Estados de características de Windows](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-optionalfeature)

Windows Sandbox es candidato para el perfil aislado. Microsoft documenta el control por CLI, la desactivación de red y la posibilidad de exponer carpetas del host en solo lectura. El ensayo debe montar únicamente la entrada del verificador, ejecutar sobre una copia interna y devolver un resultado acotado por un canal separado. La aceptación requiere verificar red deshabilitada, ausencia de acceso a un archivo señuelo fuera de la carpeta compartida, conservación del repositorio y cierre de la sesión al cancelar. La integración depende de que la característica esté habilitada y de comprobar cómo instalar o aportar los ejecutables de prueba dentro de la sesión. [CLI de Windows Sandbox](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-cli) · [Configuración](https://learn.microsoft.com/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file)
### Alternativa nativa con AppContainer

En Windows 11 Pro se creó un perfil temporal de AppContainer sin capacidades adicionales usando las funciones Win32 documentadas. El proceso de prueba arrancó y devolvió el código esperado. En un segundo proceso del mismo perfil, la lectura de un archivo señuelo fuera del contenedor falló, mientras que la misma orden desde el host pasó. Se eliminó el perfil temporal. Evidencia en `validacion-appcontainer-archivo.txt`. [Creación de procesos en AppContainer](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer)

El ensayo cubre una comprobación de archivo. Antes de integrar este perfil hace falta comprobar la ejecución de Python y Node desde copias acotadas, la salida de pruebas, la red y la cancelación de descendientes. Las comprobaciones de aislamiento de red y archivos son independientes. [Aislamiento de AppContainer](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation)
