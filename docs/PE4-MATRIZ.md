# Auditoría PE4
Commit ejecutable auditado: 2eb5eb2eabf3868b5ac13cb80863c98488b4bf51.
CI: https://github.com/mstempler/fde-microcreditos11/actions/runs/50190105741
Resultado: SUCCESS. Siete pruebas unitarias, RAG ingestado y cinco escenarios.
Windows local: siete pruebas unitarias pasan tras corregir cierre SQLite.
Evidencias JSON y Mermaid extraídos del log real de esa CI, sin recrear resultados.

| Criterio | Peso | Estado y evidencia |
|---|---:|---|
| Grafo y bucle | 20% | Verificado en demo: cuatro nodos, máximo configurable y corte a tres pasos. Planificador LLM opcional sin ejecución real. |
| Checkpointer | 15% | SQLite durable; nuevo grafo y nueva conexión recuperan el mismo thread_id. |
| Interrupt | 30% | Pausa sin mutación, aprobación ejecutada, rechazo sin escritura; ledger vinculado a parámetros. Identidad simulada. |
| MCP | 20% | tools/list y tools/call reales por stdio; dos herramientas tipadas; intento directo sin aprobación denegado. |
| Conversaciones y decisiones | 15% | Cinco trazas y decisiones técnicas. Bitácora incompleta para tres prompts independientes; un error real del código asistido corregido. |

## Recomendación
NO-GO académico: no atribuir 100% antes de resolver el requisito documental
de tres prompts y evaluar la ruta dinámica. No es una calificación del docente.
No se entrega ni se genera PDF. Diseño de tres páginas pendiente de verificar
en representación paginada; no se exporta para respetar la instrucción del usuario.

## Límites enterprise
Prototipo local con datos sintéticos. El host es confiable; el aprobador es
simulado. No constituye identidad autenticada ni auditoría inviolable.
PE5 exige ACL por caso, autenticación, concurrencia optimista y adaptador legacy.
