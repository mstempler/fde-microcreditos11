# Alcance enterprise verificado
Perfil local de referencia con datos ficticios, separado del perfil académico.
Las cuentas de prueba se autentican realmente; las decisiones de las demos son
fixtures automatizados, no aprobaciones humanas ejecutadas por una persona.

| Control | Implementación | Evidencia |
|---|---|---|
| Identidad y roles | PBKDF2, sesiones firmadas y vencimiento; ACL por caso | enterprise_tests.json |
| Aprobación obligatoria | Firma ligada a parámetros, solicitante, operación y thread | enterprise.json |
| Aislamiento | Propietario de thread, rol documental derivado, alcance inmutable | pruebas tenant/thread/RAG/scope |
| Concurrencia | Versión observada y compare-and-swap transaccional | optimistic_concurrency |
| Duplicados | Operación idempotente y deduplicación de negocio entre IDs | same_operation_replay, cross_id_business_dedup |
| Auditoría | UTC, actor, thread, operación, cadena SHA256/HMAC y ancla externa | signed_audit_metadata; tamper/truncation |
| Recuperación | Cuatro procesos: pausa, caída, reanudación y replay | recuperacion_enterprise.json |
| Respaldo y migración | Snapshot SQLite, ancla firmada, migración v0 preserva datos | backup_restore; legacy_migration |
| Contrato PE5 | Case/Receipt v1.0 y segundo adaptador de mapeo legacy | contracts.py; second_legacy_adapter_contract |
| Inyección | Fixture documental malicioso; límite de alcance externo al modelo | enterprise.json; enterprise_injection_llm.json |
| Egreso | Tests sin red; cliente restringe Responses a api.openai.com | offline.py, egress.py; dos pruebas |
| Operación | CLI de provisión/revisión/verificación/backup | PE4-RUNBOOK.md |

38 pruebas pasan en Windows y GitHub Actions. El cierre del incidente se
registra en evidencias/pe4/incidente_egreso.json y PE4-INCIDENTE-EGRESO.md. Son pruebas funcionales,
adversariales y de recuperación; no certifican seguridad absoluta ni capacidad
de producción multiusuario.

## Frontera de confianza
El administrador local y el sistema operativo custodian signing.key, usuarios,
bases y anclas fuera de Git. La cadena detecta alteración sin acceso a la clave;
un administrador que controla simultáneamente clave, DB y ancla queda fuera del
modelo. No se presenta como auditoría externa inmutable ni servicio público.
El adaptador legacy es probado contra un gateway ficticio, no un sistema real.
SSO corporativo, KMS y un backend real corresponden al contexto de despliegue.

## Incidente de egreso cerrado
La validación enterprise adaptativa se completó con LLM real, RAG PE3 real y
MCP autenticado. Un caso pendiente exige aprobación firmada y produce una
operación; el caso ya en revisión termina sin nuevas operaciones.
enterprise_adaptativo.json conserva diálogos, trazas, IDs/usage y procedencia RAG.

Auto-review había identificado telemetría de Visual Studio. El opt-out de
PowerShell debía existir antes de arrancar el proceso; el usuario lo configuró
y reinició Codex. Se verificó su valor heredado antes de la prueba exitosa.
El grafo y MCP mantienen la red bloqueada. La inferencia usa un proceso Python
-I con biblioteca estándar, destino HTTPS fijo y redirecciones prohibidas;
no se carga el SDK de trazas en ese proceso. No se habilitó telemetría ni se
eludió auto-review. La observación de cero intentos bloqueados corresponde al
proceso del grafo; no constituye una captura global de tráfico del equipo.
