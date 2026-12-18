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
Commit de código: 208b1c7b30ac9730e423cd5abe414459f77b7ce1.
35/35 pruebas pasan en Windows y CI.
PE4 push: https://github.com/mstempler/fde-microcreditos11/actions/runs/50356984963
PE4 PR: https://github.com/mstempler/fde-microcreditos11/actions/runs/50356993021
Regresión PE3: https://github.com/mstempler/fde-microcreditos11/actions/runs/50356992994
Las decisiones de demos son fixtures; no se atribuyen a un humano real.
LLM básico/adaptativo y prueba de inyección tienen evidencia separada.
La repetición adaptativa enterprise adicional fue bloqueada por auto-review
y no se incluye como ejecución completada.

## Recomendación
GO para revisión interna de los requisitos académicos con las evidencias
anteriores; no es una calificación garantizada. NO-GO para declarar terminada
la validación enterprise integral con LLM mientras su ejecución adicional
permanezca bloqueada. No se entrega, fusiona ni genera PDF.
