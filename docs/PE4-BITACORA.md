# Bitácora del asistente de código
## 17 diciembre 2026
La implementación original partió de la especificación integral del usuario.
No se atribuyen tres prompts retrospectivos a esa fase.

## 18 diciembre 2026: tres prompts reales de revisión
Archivo íntegro: evidencias/pe4/bitacora_prompts_reales.json.
Contiene texto enviado, respuesta real, response ID, modelo y tokens de usage.
Se enviaron únicamente requisitos ficticios, sin archivos ni secretos.
Los prompts se ejecutaron después de la implementación inicial y se usan como
revisión complementaria; no se atribuye su autoría al usuario.
1. Revisión de servidor MCP tipado, aprobación externa y contrato PE5.
2. Revisión de SQLite, cierre, transacciones e idempotencia.
3. Diseño de pruebas adversariales: acceso directo, esquema inválido y replay.
Las respuestas tienen presupuesto de 700 tokens: son sugerencias acotadas,
no código adoptado automáticamente ni evidencia de pruebas del proveedor.
Se rechazó el ejemplo que confunde stdio JSON artesanal con el protocolo MCP
y el ejemplo que confía en una bandera de aprobación enviada por el cliente.
El servidor usa el SDK MCP real y un ledger privado fuera de las herramientas.

## Error real detectado y corregido
Código asistido original: with sqlite3.connect() se interpretó como cierre de
conexión. En Windows las siete pruebas fallaron al eliminar la DB con WinError 32.
Corrección: contextmanager con finally: connection.close().
La misma suite pasó 7/7; con las dos nuevas regresiones pasa 9/9 en Windows.

CI #1 (50189471010): ingesta falló con AttributeError:
tokenizers.Tokenizer.enable_truncation, usando tokenizers 1.0.0.
Se fijó tokenizers==0.22.1. CI #2 y siguientes completaron ingesta y demo.

## Mejora aplicada durante la revisión
Un reinicio entre registrar aprobación y guardar checkpoint podía repetir el
INSERT y fallar. Backend.aprobar ahora acepta exactamente la misma decisión
sin duplicarla y rechaza cambios de decisión o parámetros. Dos pruebas cubren
repetición y rechazo inmutable. No se atribuye este hallazgo al modelo.

Ejecución local con SDK real: el proxy SOCKS del entorno requirió socksio, dependencia opcional de transporte. Se añadió a requirements-pe4.txt; no se alteró el proxy ni se desactivó TLS.

## Endurecimiento enterprise, 18 diciembre 2026
Se agregaron identidad autenticada de prueba, ACL, aprobación firmada,
control optimista, ancla de auditoría, recuperación multiproceso y adaptador.
35 pruebas aprobadas en Windows y CI del commit 208b1c7.
La prueba multiproceso confirmó caída exit_code=23 después de aprobar y
reanudación/replay con una sola escritura. No es una caída inventada.
La repetición adaptativa enterprise fue detenida por auto-review por
telemetría no autorizada. No se contabiliza ni se intenta eludir ese bloqueo.

## Cierre del incidente, 18 diciembre 2026
El bloqueo posterior identificó telemetría de Visual Studio. El usuario
estableció el opt-out antes del arranque y reinició Codex; la herramienta
confirmó el valor heredado. El grafo y MCP se mantuvieron sin red, con inferencia
en worker stdlib aislado. Se corrigió UnicodeDecodeError real con -X utf8.
38 pruebas pasan; la ejecución final terminó exit_code=0 con dos sesiones,
siete llamadas LLM reales, una operación aprobada y cero operaciones nuevas
en la segunda. Ver PE4-INCIDENTE-EGRESO.md y los JSON finales. Los intentos
anteriores bloqueados no se cuentan como ejecuciones completadas.
