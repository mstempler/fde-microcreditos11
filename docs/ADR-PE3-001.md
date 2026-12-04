# ADR-PE3-001 — Arquitectura RAG segura y evaluación

Estado: aceptada para la pre-entrega académica; no certifica producción.

## Contexto y objetivo
Seis documentos sintéticos, cuatro roles y 10 preguntas de evaluación.
El objetivo es recuperar políticas pertinentes con permisos aplicados
antes de exponer fragmentos a la capa de respuesta.

## Decisiones
1. **ChromaDB local persistente.** Facilita instalación, pruebas y auditoría
sin credenciales ni costos externos. Pinecone sería preferible cuando
se justifiquen operación gestionada, alta disponibilidad, escalado y
controles operativos contratados. Requiere evaluar costos, residencia
de datos, aislamiento y latencia; no se han medido aquí.
2. **Chunking A por sección.** 18 fragmentos de 78 a 155 caracteres,
con IDs de documento/sección para citas específicas.
3. **Chunking B por documento.** Seis fragmentos de 286 a 380
caracteres; reduce unidades indexadas, pero la unidad de cita es
menos granular y mezcla secciones.
4. **ACL antes de recuperación.** Los filtros `allow_<rol>` se
aplican en las consultas ChromaDB tanto vectoriales como en el
corpus permitido para BM25. Un rol desconocido se rechaza.
5. **Recuperación híbrida.** BM25 + vectorial, fusionados con RRF
(`k=60`); permite capturar términos exactos y similitud semántica.
6. **Respuesta conservadora.** PE3 devuelve extractos autorizados o
reglas determinísticas con fuentes. No invoca un LLM; por tanto,
no se acredita una prueba de no filtración a un prompt LLM.

## Evidencia cuantitativa observada
Ocho preguntas con respuesta esperada; dos preguntas sin evidencia
se prueban como abstenciones, no integran el denominador de Recall.

| Configuración | Vectorial Recall@3 | Híbrido Recall@3 |
|---|---:|---:|
| A: 18 secciones | 6/8 | 8/8 |
| B: 6 documentos | 8/8 | 8/8 |

En A, Q05 y Q06 fallan con vectorial Top 3 y se recuperan con
híbrido Top 3. En A, Recall@1 vectorial es 4/8 y el híbrido 5/8.
Q09 mejora en Top 1; Q05 y Q06 no mejoran en Top 1.

**Interpretación:** A se elige por granularidad de trazabilidad,
no por superioridad global de Recall. La comparación A/B usa
unidades de relevancia diferentes (sección frente a documento);
por tanto, no permite inferir una ventaja general de recuperación.

## Controles y límites
- Golden Set: 10/10 en la ejecución local observada.
- ACL: 32 búsquedas verificadas.
- Integración y abstención: 6/6.
- Pruebas adversariales: 21/21 observadas localmente; incorporadas
  a CI para regresión.
- El corpus es sintético y pequeño: no demuestra robustez ante
  escala, adversarios reales, multitenancy ni calibración de confianza.
- `responder()` combina evidencia recuperada con reglas
  determinísticas; la correspondencia semántica de todas las
  políticas y ramas no está formalmente demostrada.
- No se han medido costos ni latencias comparables entre A y B.
- Los resultados anteriores son observaciones, no garantías.

## Reproducibilidad
```powershell
.\.venv-pe3\Scripts\python.exe -m src.rag.ingesta
.\.venv-pe3\Scripts\python.exe -m tests.verificar_acl_pe3
.\.venv-pe3\Scripts\python.exe -m tests.verificar_golden_pe3
.\.venv-pe3\Scripts\python.exe -m tests.verificar_integracion_pe3
.\.venv-pe3\Scripts\python.exe -m tests.verificar_cierre_pe3
.\.venv-pe3\Scripts\python.exe -m tests.verificar_adversarial_pe3
.\.venv-pe3\Scripts\python.exe -m scripts.comparar_chunking_pe3
.\.venv-pe3\Scripts\python.exe -m scripts.medir_recuperacion_pe3
```

CI: `.github/workflows/pe3.yml`, ejecutada sobre Ubuntu y Python 3.11.

## Preservación
No se modifican archivos de implementación, pruebas o evidencias PE2.

## Verificación de cierre

La comparación original de unidades distintas queda como referencia
histórica. El script corregido lleva ambas configuraciones a documentos
únicos y aplica Top 3 tras deduplicar. En el corpus sintético, ambos
índices obtienen 8/8 en modo vectorial y 8/8 en híbrido. El gestor tiene
sólo tres documentos accesibles, lo que limita la capacidad del corte
Top 3 documental para distinguir rankings. En Top 3 de secciones, se
mantiene el resultado de 6/8 vectorial y 8/8 híbrido.

PE3 conserva el modo extractivo y agrega una ruta opcional con modelo.
La prueba usa el SDK real contra un transporte HTTP simulado, captura
el cuerpo serializado y verifica que la evidencia restringida no se
incluya. Las solicitudes sin soporte autorizado no llegan al modelo.
La extracción se acepta sólo si el texto devuelto coincide con la
sección enviada. La prueba no mide calidad ni disponibilidad del
proveedor en vivo.

La respuesta estructurada aplica la revisión humana fuera del rango
1-30 especificado por MOR-01. Se verifican 0, 1, 10, 11, 20, 21, 30 y 31.
La CI incorpora la prueba de transporte, las comprobaciones de frontera
y ambos scripts de medición.
