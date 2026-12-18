# Matriz de cumplimiento PE4
Rama exclusiva pe4-orquestacion-supervisada. PR #3 en borrador.
Base PE3 preservada: 2ec3bd53924cb8d645e39a07156717e06010e174.
El ajuste tokenizers del workflow heredado existe solo en la rama PE4.

| Rúbrica | Peso | Evidencia |
|---|---:|---|
| Grafo y bucle limitado | 20% | graph.py: decidir, ejecutar_herramienta, pedir_aprobacion, responder; máximo configurable 1–30; corte explícito; grafo.mmd |
| Persistencia | 15% | MemorySaver probado; SQLite durable; mismo thread_id; recuperación en cuatro procesos |
| Aprobación humana | 30% | interrupt; aprobación y rechazo sin bypass; perfil enterprise con identidad autenticada, decisión firmada y parámetros ligados |
| MCP probado | 20% | SDK real stdio; tools/list, tools/call; entradas/salidas tipadas; validación y denegación de escritura directa |
| Conversaciones y decisiones | 15% | Cinco conversaciones completas; trazas, tres prompts reales posteriores de revisión y error corregido |

## Evidencias obligatorias
| Requisito | Archivo o referencia |
|---|---|
| Dos consultas sin escritura | conversaciones.json, dos primeros escenarios |
| Escritura aprobada | conversaciones.json y enterprise.json |
| Escritura rechazada sin ejecución | conversaciones.json y enterprise.json |
| Límite alcanzado | conversaciones.json, quinto escenario |
| Reanudación mismo thread_id | conversaciones.json; recuperacion_enterprise.json |
| Tres prompts reales | bitacora_prompts_reales.json; PE4-BITACORA.md |
| Error real corregido | PE4-BITACORA.md, cierre SQLite/WinError 32 |
| Necesidad del agente | README_PE4.md, decisión adaptativa; adaptativo_real.json |
| Criterio de aprobación | Toda mutación de negocio, independiente del modelo |
| Justificación del límite | Seis decisiones para consulta, contraste y cierre; cota técnica |
| Capturas complementarias | screenshots/ci-enterprise-35.png; JSON como fuente primaria |

## Valor adicional enterprise
Identidad, ACL por caso/thread, aprobación firmada, auditoría UTC encadenada,
deduplicación, concurrencia optimista, inyección, respaldo/restauración,
migración y segundo adaptador legacy tienen pruebas concretas.
Ver PE4-ALCANCE-ENTERPRISE.md y PE4-RUNBOOK.md.

## Resultado comprobado
38/38 pruebas pasan en Windows y CI.
Código de aislamiento validado: d49455312afdef2d1d79b29570e7b3d76e2d9cce.
RAG de la ejecución final: runs 50362419349 y 50362925125.
CI y regresión final: consultar checks del PR #3.
Las decisiones de demos son fixtures; no se atribuyen a un humano real.
LLM básico/adaptativo y prueba de inyección tienen evidencia separada.
La ejecución enterprise adaptativa se completó tras desactivar telemetría de
arranque y aislar la inferencia: siete llamadas LLM reales, un cambio aprobado
y cero operaciones nuevas para el caso ya revisado. Archivos:
enterprise_adaptativo.json e incidente_egreso.json.

## Recomendación
GO para revisión interna de los requisitos académicos con las evidencias
anteriores y del valor enterprise definido para PE4. Incidente cerrado y
validación adicional completada; no es una calificación garantizada ni una
certificación de producción. Pendiente únicamente la aprobación interna del
usuario. No se entrega, fusiona ni genera PDF.
