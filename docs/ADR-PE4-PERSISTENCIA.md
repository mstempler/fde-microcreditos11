# ADR PE4: MemorySaver y persistencia durable
## Decisión
La consigna menciona MemorySaver. Se conserva compatibilidad por inyección
del checkpointer en crear_grafo y una prueba ejecutada con MemorySaver:
tests/test_pe4.py, PersistenciaMemorySaver.
La demo operativa usa AsyncSqliteSaver para persistir el mismo estado en disco.

## Verificación y límites
MemorySaver: pausa real con interrupt, reconstrucción del grafo con el mismo
saver y thread_id, rechazo y diálogo final. Es memoria efímera, no sobrevive
al cierre del proceso.
SQLite: la demo abre otra conexión, reconstruye el grafo y recupera la tarea
pendiente con el mismo thread_id. La DB de prueba es temporal y se elimina
al terminar. No se afirma haber probado caída abrupta ni reinicio completo.
Para uso persistente se debe ubicar el archivo fuera de TemporaryDirectory
y resolver autorización del thread_id antes de exponerlo a usuarios.

## Trade-off
SQLite agrega almacenamiento y manejo de archivos, a cambio de checkpoints
durables. MemorySaver simplifica pruebas efímeras. Se demuestra la opción
literal de la consigna y se justifica la opción durable del prototipo.
