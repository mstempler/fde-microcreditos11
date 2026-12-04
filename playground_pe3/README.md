# MicroCréditos11 PE3 · RAG Security & Decision Playground

Demo interactiva y local con seis fragmentos ficticios. El selector simula
identidades de gestor y supervisor. La aplicación solo carga el corpus
`SYN-*` de este directorio. Funciona sin credenciales, servicios externos
ni acceso al índice o a los documentos de PE3.

## Ejecutar desde la raíz

Con Python 3.11 o 3.12, en un entorno virtual:

```powershell
python -m pip install -r playground_pe3/requirements.txt
python -m streamlit run playground_pe3/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Abrí [el Playground local](http://localhost:8501). En la barra lateral,
cargá un ejemplo y pulsá **Comparar métodos**. Podés editar la consulta.

| Recorrido | Resultado esperado |
| --- | --- |
| Respuesta con cita | Ambos métodos citan `SYN-01`. Expandí un fragmento para ver el texto y los puntajes. |
| Denegación por rol | Gestor recibe una denegación sin fragmentos ni citas. |
| Misma consulta como supervisor | Ambos métodos citan el fragmento ficticio permitido para ese rol. |
| Fuera del corpus | Ambos métodos se abstienen. |
| Comparar ranking | Con «Atraso y disputa», la búsqueda vectorial cita mora. El aporte léxico de «disputa» hace que la híbrida cite derivación por reclamo. |
| Golden Set | El botón de evaluación ejecuta los once casos y muestra el desglose por método. |

## Reproducir

```powershell
python -m playground_pe3.golden
python -m unittest discover -s playground_pe3 -v
```

Recall@3 mide la presencia de la fuente esperada en los tres primeros
resultados. La tasa de citas correctas mide la coincidencia exacta con la
fuente esperada. Ambas usan siete preguntas con fuente esperada. La exactitud
de decisión usa los once casos. El contador de fugas registra casos que
devuelven una fuente que el rol no puede ver. Las pruebas verifican el cambio
de rol y los recorridos de seguridad en la interfaz.

## Alcance

La ACL filtra fragmentos antes del ranking. El detector por vocabulario emite
una denegación explícita para el tema simulado de excepciones. El coseno usa
vectores dispersos de términos normalizados con un diccionario fijo de sinónimos.
El método híbrido suma coseno (70 %) y coincidencia exacta de términos de
consulta (30 %). A partir de 0,30, se cita textualmente el primer fragmento.
El puntaje indica relevancia y puede producir falsos positivos en consultas
libres. El Golden Set describe este corpus y estas consultas.

El motor académico de PE3 usa ChromaDB, BM25 y RRF. Sus pruebas se ejecutan
por separado según [README_PE3.md](../README_PE3.md).
Una implementación enterprise requiere autenticación, roles efectivos,
auditoría y evaluación sobre datos autorizados antes de su uso.
