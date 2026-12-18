# PE4: agente supervisado
Base preservada: pe3-hardening, 2ec3bd53924cb8d645e39a07156717e06010e174.
Rama exclusiva: pe4-orquestacion-supervisada. No se modifica Playground.

## Reproducir con Python 3.11
```sh
pip install -r requirements-pe4.txt
python -m unittest discover -s tests -p test_pe4.py -v
python -m src.rag.ingesta
python -m src.pe4.demo
```
Salidas: evidencias/pe4/conversaciones.json y grafo.mmd.
La demo usa MCP stdio real y un plan guionado para reproducibilidad.
No representa una conversación con un LLM real.
Planificador opcional: src.pe4.planner.Planificador, pasarlo como planner a crear_grafo.
El LLM decide una herramienta por iteración en función de mensajes y observaciones.
Las pruebas no necesitan API key. El planificador real requiere OPENAI_API_KEY.
MAX_PASOS se configura al construir el grafo (1–30; predeterminado 6; demo 3).

## Frontera de confianza
El proceso host local es confiable y recibe la decisión humana.
El servidor MCP expone solo leer_caso y actualizar_caso. Nunca aprobar.
La aprobación se vincula a operación y hash de parámetros en un ledger privado.
No hay autenticación de usuarios de red: el actor supervisor es una identidad
simulada del host. No exponer el host ni SQLite como servicio público.
Un cliente MCP directo no puede escribir sin una aprobación registrada.
La transacción SQLite guarda resultado, operación y auditoría atómicamente.
Repetir la misma operación devuelve el resultado sin duplicar la mutación.
Cualquier error de herramienta termina con derivación; no hay reintento ciego.
Los checkpoints y la DB contienen datos sintéticos; ubicarlos fuera de Git.
No reutilizar IDs de thread entre personas; el host debe resolver identidad
y autorizar acceso al thread antes de ofrecer una interfaz multiusuario.

## Decisiones y PE5
Un agente permite elegir consultas sucesivas según evidencia y estado;
un flujo fijo alcanza para los cinco escenarios guionados, pero no prueba
la adaptación del LLM. La ruta dinámica cuenta con tres escenarios reales adicionales; esto no equivale a una evaluación estadística de calidad.
Toda mutación de negocio requiere aprobación explícita; leer políticas no.
Se permiten seis decisiones como presupuesto inicial para consultar política,
leer caso, contrastar evidencia, proponer cambio y cerrar con margen.
El límite es una cota técnica, no una cifra optimizada empíricamente.
SQLite durable permite reanudación por thread_id; MemorySaver puede inyectarse
para un demo efímero, pero pierde estado al reiniciar el proceso.
PE5 sustituirá Backend por un adaptador legacy conservando operación idempotente,
tipos y aprobación. Requiere identidad verificada, ACL por caso, versionado
optimista para evitar cambios entre aprobación y ejecución y auditoría externa.

## Estado
No se ha realizado entrega académica ni exportación PDF.
Ver docs/PE4-BITACORA.md para limitaciones probatorias.

## Validación con modelo real (opcional, con costo de API)
Guardar OPENAI_API_KEY en .env local, excluido por .gitignore, y ejecutar:
`python -m src.pe4.live`
Solo transmite consultas y casos ficticios; store=False. La aprobación sigue
simulada por el host y nunca la decide el modelo. Evidencia: llm_real.json.
El 18/12/2026 pasaron lectura, aprobación y rechazo con gpt-4.1-mini:
2, 2 y 1 llamadas reales respectivamente, con ID y usage por llamada.
La demo de cinco conversaciones permanece determinista y reproducible sin clave.
No activar llamadas de API pagas automáticamente en CI.

Google Docs confirmó tres páginas en vista paginada sin exportar PDF.
Ver docs/PE4-MATRIZ.md para la auditoría final y las limitaciones de producción.

## Cierre de evidencias: diálogos y decisión adaptativa
conversaciones.json y llm_real.json conservan mensajes completos, respuesta_final,
traza, pausa y estado antes/después. Las decisiones de aprobación de las demos
son explícitamente simuladas. El modelo no aprueba escrituras.
responder construye su salida con datos y citas de herramientas ejecutadas,
sin agregar una explicación generada que no pueda verificarse contra ellas.

### Caso adaptativo con RAG PE3 real
En un entorno confiable con dependencias instaladas y RAG ingestado:
`python -m src.pe4.adaptive`
La misma consulta se ejecuta sobre dos estados: pendiente y en_revision.
El LLM elige herramientas según lo observado. La prueba exige recuperar RES-02
y leer el caso en ambas sesiones, una escritura aprobada en la primera y
cero nuevas operaciones en la segunda.

### Transporte remoto usado en la evidencia
Windows bloqueó una DLL de gRPC del entorno local. No se desactivó esa política.
Se ejecutó el RAG original en GitHub Actions y el grafo/LLM/MCP localmente,
con un adaptador de solicitudes/respuestas correlacionadas, no con un stub.
`python -m src.pe4.adaptive --rag-remoto`
1. El adaptador emite .runtime/rag_bridge/<id>.request.json.
2. Se versiona esa solicitud ficticia en evidencias/pe4/solicitud_rag.json.
3. El workflow PE4 ingesta el corpus y ejecuta src.pe4.rag_job con buscar() PE3.
4. El artefacto respuesta_rag_ci.json o la línea PE4_RAG_RESULT del log contiene
   ID, consulta, rol, k, fuentes, run_id y commit de procedencia.
5. Se guarda esa respuesta en .runtime/rag_bridge/<id>.response.json.
6. El grafo verifica correspondencia y continúa; repite si aparece otra consulta.
La clave del proveedor permanece local; no se envía a GitHub ni se versiona.
El transporte remoto es una alternativa de demostración, no un servicio
de producción. El modo local mantiene el RAG PE3 sin cambios.
Persistencia: docs/ADR-PE4-PERSISTENCIA.md.
Alcance enterprise: docs/PE4-ALCANCE-ENTERPRISE.md.

## Perfil enterprise autenticado
Usar src.pe4.enterprise_backend y enterprise_client para identidad, ACL,
aprobación firmada, concurrencia y auditoría. El perfil académico anterior
permanece como demostración reproducible de la rúbrica.
Ejecutar python -m src.pe4.validate_enterprise para las 38 pruebas completas.
Resultados, runbook y alcance: docs/PE4-MATRIZ.md, docs/PE4-RUNBOOK.md y
docs/PE4-ALCANCE-ENTERPRISE.md. Esos documentos actualizan los límites de
los apartados históricos de este README. La ejecución adaptativa enterprise
adicional se completó con siete llamadas reales, una escritura aprobada y cero
nuevas operaciones sobre el caso revisado. Incidente y aislamiento:
docs/PE4-INCIDENTE-EGRESO.md; ejecutar python -m src.pe4.incident_validation.
