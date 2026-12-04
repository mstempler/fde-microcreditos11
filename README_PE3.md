# PE3 — RAG seguro para MicroCréditos11

PE3 indexa seis documentos sintéticos como 18 secciones en ChromaDB.
Aplica los permisos por rol dentro de la base antes de recuperar candidatos
para el ranking vectorial y BM25. RRF fusiona ambos rankings.

## Respuestas

- `consultar(datos)` devuelve la sección autorizada que responde a la
  intención o deriva a un humano con respuesta nula y fuentes vacías.
- `consultar_con_modelo(datos)` habilita la ruta con OpenAI. El modelo
  recibe únicamente la sección autorizada seleccionada, sin la consulta,
  otros candidatos ni los campos del caso. La salida debe coincidir
  literalmente con el fragmento para poder publicarse. Requiere
  `OPENAI_API_KEY`. Las pruebas interceptan la solicitud HTTP serializada.
- `responder(entrada)` aplica las reglas estructuradas de gestión y deriva
  la mora fuera de 1 a 30 días según D01/MOR-01. El esquema PE3 acepta
  valores no negativos para poder representar la derivación. Los esquemas
  y el motor de PE2 se conservan.

## Reproducibilidad

Ejecutar desde la raíz, con Python 3.11 y un índice nuevo:

```powershell
python -m pip install -r requirements.txt
python -m src.rag.ingesta
python -m tests.verificar_acl_pe3
python -m tests.verificar_golden_pe3
python -m tests.verificar_integracion_pe3
python -m tests.verificar_cierre_pe3
python -m tests.verificar_adversarial_pe3
python -m tests.verificar_modelo_pe3
python -m scripts.comparar_chunking_pe3
python -m scripts.medir_recuperacion_pe3
```

La comparación por documento proyecta y deduplica las secciones de A
antes del Top 3 y usa la misma referencia documental en B. La evaluación
por sección se conserva en un script separado. Véase el
[ADR-PE3-001](docs/ADR-PE3-001.md).
