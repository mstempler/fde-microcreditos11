# Cierre del incidente de telemetría PE4
Estado: RESUELTO para la validación solicitada. Fecha: 18 diciembre de 2026.
Alcance: incidente aislado y actualización del entregable PE4; sin cambios en
PE1–PE3 originales, Playground, entrega académica, merge o generación de PDF.

## Observación y corrección
Auto-review detuvo ejecuciones e identificó un destino de telemetría de Visual
Studio. No proporcionó captura del payload; no se afirma que hubo filtración.
Configurar el opt-out dentro de un proceso PowerShell ya iniciado no bastó.
La documentación de Microsoft exige definir POWERSHELL_TELEMETRY_OPTOUT antes
de arrancar PowerShell:
https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_telemetry?view=powershell-7.6

Con autorización explícita, el usuario configuró el valor de usuario y reinició
Codex. Se verificó process_optout=1 y user_optout=1 antes de la ejecución final.
El entorno negó modificar el registro desde las herramientas; el paso humano
fue real y necesario. No se autorizó el envío de telemetría ni se desactivó
auto-review.

## Aislamiento aplicado
incident_validation bloquea la red del grafo; MCP stdio también permanece sin
red. El planificador lanza Python -I -X utf8 con biblioteca estándar y un
entorno mínimo. El worker llama únicamente al endpoint HTTPS Responses fijo,
sin redirecciones ni SDK de trazas. La clave se entrega solo a ese worker;
no aparece en mensajes, trazas ni artefactos públicos.
La opción UTF-8 corrige un UnicodeDecodeError real entre procesos Windows.
Tres nuevas pruebas sin red verifican destino fijo, rechazo de redirecciones
y payload inesperado, y filtrado de entorno/procedencia.

## Resultado real
Proceso final: exit_code=0, sin nuevo rechazo de auto-review.
- enterprise-adaptive-pending: cuatro llamadas reales; lectura MCP, RAG PE3,
  interrupt, aprobación firmada de fixture y exactamente una operación.
- enterprise-adaptive-reviewed: tres llamadas reales; lectura y RAG, cierre
  sin interrupt ni nuevas operaciones.
Las decisiones de revisión son fixtures automatizados con identidades de
prueba autenticadas; no se atribuyen a una persona en vivo.

enterprise_adaptativo.json conserva mensajes, respuesta, traza, ID del
proveedor, usage, hash del payload y procedencia correlacionada del RAG.
incidente_egreso.json registra opt-out heredado, políticas y resultado.
Se observaron cero intentos de red bloqueados en el host del grafo; esto no es
una captura de todo el tráfico del equipo ni una garantía universal.
38/38 pruebas pasan localmente y en CI. La recuperación multiproceso, auditoría,
deduplicación y contrato PE5 conservan sus evidencias previas.

## Decisión
GO para aprobación interna del entregable PE4 y su valor enterprise acotado.
No quedan pruebas pendientes del incidente. El documento mantiene tres páginas
y espera la aprobación del usuario antes de cualquier entrega o PDF.
