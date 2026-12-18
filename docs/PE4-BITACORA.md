# Bitácora verificable de implementación
Fecha local: 17 diciembre 2026. Trabajo asistido en este chat.

## Prompts de trabajo usados por el asistente al componer el código
Estos son objetivos internos de implementación, no mensajes adicionales atribuidos al usuario.
1. Construir un servidor MCP stdio con lectura tipada y escritura protegida por una aprobación vinculada a parámetros.
2. Integrar el cliente MCP real al grafo LangGraph con interrupt y checkpointer SQLite, preservando el RAG PE3.
3. Producir cinco escenarios reproducibles y pruebas adversariales de rechazo, alteración de parámetros e idempotencia.

Limitación documental: el único prompt del usuario es la especificación integral PE4. Los tres textos anteriores describen etapas de trabajo; no constituyen tres prompts independientes enviados por el usuario a una herramienta de código. No se presentan como evidencia académica completa de ese requisito.

## Error real detectado
CI inicial #1, job 154782766356, ingesta: AttributeError en tokenizers.Tokenizer.enable_truncation.
La dependencia transitiva tokenizers 1.0.0 rompió la API usada por ChromaDB.
Corrección: fijar tokenizers==0.22.1 en requirements-pe4.txt.
La confirmación del arreglo depende de la siguiente ejecución CI.

## Error del código asistido, detectado en Windows
La versión inicial usaba with sqlite3.connect() suponiendo que cerraba la conexión. Solo gestiona transacciones; no cierra el descriptor. Las 7 pruebas fallaron al limpiar archivos con WinError 32. Se reemplazó connect por contextmanager con finally: connection.close(). Prueba de regresión: la misma suite elimina la base temporal en tearDown.

El arreglo tokenizers fue confirmado por CI #2 (50189760381): instalación, ingesta, siete pruebas y demo MCP completadas. El fix Windows y nuevas verificaciones se validan en CI posterior.
