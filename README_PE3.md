# PE3 — RAG seguro para MicroCréditos11



\## Objetivo

Implementar recuperación documental híbrida con control de acceso por roles, trazabilidad de fuentes y abstención ante evidencia insuficiente. Se utilizan documentos sintéticos.



\## Arquitectura

\- Ingesta: `src/rag/ingesta.py`.

\- Base vectorial: ChromaDB persistente.

\- Corpus: seis documentos y 18 fragmentos por sección.

\- Metadatos: documento, sección, versión, fragmento y roles.

\- Recuperación: `src/rag/busqueda.py`.

\- Algoritmos: búsqueda vectorial, BM25 y Reciprocal Rank Fusion.

\- Seguridad: filtros ACL aplicados en ChromaDB antes de recuperar.

\- Consulta documental: `src/rag/consulta.py`.

\- Respuesta estructurada: `src/rag/respuesta.py`.



\## Decisiones técnicas

El chunking por sección preserva referencias documentales precisas. ChromaDB permite ejecución local y persistencia sin infraestructura externa. Pinecone sería una alternativa gestionada cuando se justifiquen sus costos y requisitos operativos.



\## Evaluación observada

\- Golden Set: 10/10 casos aprobados.

\- ACL: 32 búsquedas verificadas.

\- Integración y abstención: 6/6.

\- Chunking A, vectorial, Recall@3: 6/8.

\- Chunking A, híbrido, Recall@3: 8/8.

\- Chunking B, vectorial e híbrido, Recall@3: 8/8.

\- Q05 y Q06: recuperación híbrida superior a vectorial en A.



La comparación A/B evalúa unidades diferentes: secciones frente a documentos completos. No demuestra superioridad global de A.



\## Reproducibilidad

Ejecutar desde la raíz del repositorio, con dependencias instaladas:



```powershell

python -m src.rag.ingesta

python -m tests.verificar\_acl\_pe3

python -m tests.verificar\_golden\_pe3

python -m tests.verificar\_integracion\_pe3

python -m tests.verificar\_cierre\_pe3

```



\## Seguridad y limitaciones

Los permisos se filtran dentro de las consultas a ChromaDB. PE3 utiliza extracción documental y decisiones determinísticas, sin llamadas a un LLM en este flujo. No se afirma haber probado la seguridad de un prompt LLM. Las mediciones corresponden a un corpus sintético reducido y no prueban escalabilidad de producción.



\## Preservación de PE2

Los contratos, motor, scripts y evidencias de PE2 permanecen fuera del alcance de modificaciones de PE3.



\## Estado

Documentación preliminar. Pendientes: pruebas adversariales, CI ejecutada, comparación adicional de chunking e informe académico final.
