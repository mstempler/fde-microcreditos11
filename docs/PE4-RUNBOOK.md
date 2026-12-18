# Operación PE4
Python 3.11; instalar requirements-pe4.txt en entorno aislado.
No versionar .env, .runtime, DB, contraseñas, tokens ni signing.key.

## Validar sin proveedor
```sh
python -m src.pe4.validate_enterprise
python -m src.pe4.enterprise_demo
python -m src.pe4.recovery_test
python -m src.rag.ingesta
python -m src.pe4.demo
```
La suite registra nombre y resultado de cada prueba en enterprise_tests.json.
CI conserva JSON, Mermaid y log. Las llamadas pagas no se disparan en CI.

## Provisión y revisión humana
```sh
python -m src.pe4.enterprise_admin provision --db .runtime/enterprise.sqlite --user solicitante --roles read request --cases MC-001
python -m src.pe4.enterprise_admin provision --db .runtime/enterprise.sqlite --user supervisor --roles read approve --cases MC-001
python -m src.pe4.enterprise_admin review --db .runtime/enterprise.sqlite --user supervisor --request .runtime/solicitud.json --output .runtime/decision.json
```
Contraseñas por entrada oculta, mínimo 16 caracteres. El operador ve la
solicitud exacta y escribe APPROVE o REJECT. La decisión vence a los cinco
minutos. El host pasa el contenido a Command(resume=decision) y conserva el
thread_id original. No existe una herramienta MCP que emita aprobaciones.
El código integrador debe usar EnterpriseBackend y enterprise_client.cliente;
backend.py/server.py corresponden al perfil académico de identidad simulada.

## Auditoría y respaldo
```sh
python -m src.pe4.enterprise_admin verify --db .runtime/enterprise.sqlite
python -m src.pe4.enterprise_admin backup --db .runtime/enterprise.sqlite --output .runtime/backup.sqlite
```
Custodiar el snapshot, su ancla y el directorio identity de forma separada y
con permisos del usuario del servicio. Restaurar hacia una ruta nueva con
la misma autoridad de firma, verificar auditoría antes de usarla y conservar
la base original. La prueba backup_restore ejecuta este procedimiento.
No copiar una base activa como si fuera un archivo independiente.

## Fallas
Si cambia la versión entre lectura y ejecución, detener y revisar nuevamente;
no reutilizar la aprobación para parámetros nuevos. Rechazo, vencimiento,
firma inválida o aislamiento denegado no permiten escritura.
Después de una caída, reabrir checkpointer y base con el mismo thread:
el replay devuelve el recibo existente, sin segunda mutación.
Un fallo de auditoría exige detener operaciones y preservar DB/ancla/logs.

## Red y evidencia
Recuperación y MCP stdio se prueban con red bloqueada. Desactivar telemetría
opcional no equivale a probar que cualquier dependencia carece de egreso.
egress.py restringe el cliente al endpoint Responses oficial; sus tests
incluyen destino ajeno denegado y transporte oficial simulado.
La validación adaptativa enterprise se ejecuta con python -m src.pe4.incident_validation.
El host y MCP tienen red bloqueada; solo el worker aislado llama Responses.
En PowerShell, POWERSHELL_TELEMETRY_OPTOUT=1 debe existir antes del arranque.
Ver PE4-INCIDENTE-EGRESO.md para causa observada, corrección y prueba real.
Ver PE4-ALCANCE-ENTERPRISE.md para la delimitación exacta.
