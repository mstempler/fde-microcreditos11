# Alcance enterprise verificable
## Controles implementados
- Aprobación externa al LLM mediante interrupt y ledger privado.
- Vinculación de decisión al identificador de operación y parámetros.
- Transacción atómica de escritura, operación idempotente y evento de auditoría.
- Decisión previa inmutable y aprobación repetida idempotente.
- ACL documental del RAG PE3 y herramientas MCP con entradas tipadas.
- Límite de herramientas y cierre explícito; CI y evidencias reproducibles.

## Límites que siguen abiertos para PE5
| Control | Alcance actual | Trabajo pendiente |
|---|---|---|
| Identidad | Supervisor simulado por host confiable | Autenticar actor y autorizar rol/caso/thread |
| Auditoría | SQLite local con secuencia y eventos | Timestamp UTC, correlación completa, retención e integridad externa |
| Duplicados | Misma operation_id y parámetros | Deduplicación semántica entre IDs diferentes según negocio |
| Concurrencia | Transacciones SQLite | Versión esperada del caso y conflicto entre revisión y ejecución |
| Legacy | Backend concentra acceso; tools MCP estables | Adaptador real, contrato versionado, modelos de salida y pruebas |
| Recuperación | Nueva conexión recupera checkpoint | Reinicio abrupto, backup, migración y runbook operativo |
| Adversariales | Nueve controles backend y dos ataques MCP | Prompt injection, aislamiento de tenants y carreras concurrentes |

No se presenta como sistema listo para producción. El GO de PE4 es académico
y de revisión interna, no una autorización de despliegue de negocio real.
