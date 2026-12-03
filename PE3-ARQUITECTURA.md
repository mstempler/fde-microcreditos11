# PE3 — RAG con control de acceso

## Arquitectura
1. Ingesta de seis documentos sintéticos en ChromaDB persistente.
2. Fragmentación por sección: 18 fragmentos con identificadores estables.
3. Metadatos: documento, sección, versión y roles autorizados.
4. ACL aplicada antes de la recuperación vectorial y BM25.
5. Fusión de resultados mediante Reciprocal Rank Fusion (RRF).
6. Verificación determinística de intención y evidencia.
7. Respuesta documental con cita o abstención y revisión humana.

## Resultados
- ACL: 32 búsquedas verificadas.
- Golden Set: 10/10 casos conocidos.
- Vectorial Recall@3: 6/8.
- Híbrido Recall@3: 8/8.
- Dos preguntas sin respuesta: abstención correcta.

## Estrategia de fragmentación
A: 18 fragmentos por sección, de 78 a 155 caracteres.
B: 6 documentos completos, de 286 a 380 caracteres.

A permite citar la sección exacta y reducir contexto irrelevante.
B recuperó 8/8 documentos con búsqueda vectorial, pero su métrica
es documental y no directamente comparable con la granularidad de A.

Se adopta A con recuperación híbrida.

## Elección de base vectorial
ChromaDB: persistencia local, bajo costo operativo y reproducibilidad.
Pinecone: alternativa administrada para escalamiento y operación remota.

ChromaDB es suficiente para el volumen y objetivos de esta entrega.

## Limitaciones
El verificador de intención es determinístico y específico del corpus.
No garantiza comprensión semántica de consultas nuevas.
La similitud de recuperación no constituye evidencia de veracidad.
Los documentos y los casos son sintéticos; no contienen datos reales.
