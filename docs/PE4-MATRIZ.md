# Matriz de cumplimiento PE4
Base preservada: pe3-hardening, 2ec3bd53924cb8d645e39a07156717e06010e174.
Rama: pe4-orquestacion-supervisada. PR #3 en borrador, sin fusionar.
Código y entregables PE1–PE3, ramas originales y Playground preservados.
Solo se ajusta en la rama PE4 el workflow heredado de regresión PE3: se fija
tokenizers==0.22.1 al instalar dependencias. No se omite ninguna prueba.

| Criterio oficial | Peso | Evidencia verificable |
|---|---:|---|
| Grafo y bucle limitado | 20% | src/pe4/graph.py; cuatro nodos requeridos, corte explícito con MAX_PASOS configurable 1–30. Grafo exportado en evidencias/pe4/grafo.mmd. |
| Estado persistente | 15% | MemorySaver probado literalmente en test_pe4.py; AsyncSqliteSaver recupera la pausa mediante otra conexión en demo.py. ADR justifica ambas opciones. |
| Aprobación humana | 30% | Interrupt muestra herramienta y parámetros. Casos aprobado/rechazado y pausa sin escritura. Ledger privado ligado a parámetros; decisiones inmutables e idempotentes. Supervisor simulado. |
| Servidor MCP | 20% | SDK MCP stdio real, dos tools tipadas, tools/list y tools/call; JSON con schemas, resultados y denegación de bypass directo en conversaciones.json. |
| Conversaciones, trazas y decisiones | 15% | Cinco escenarios deterministas con diálogo completo; tres básicos y dos adaptativos con LLM real; tres prompts reales de revisión, error de código corregido y decisiones en README_PE4.md. |

## Evidencia de ejecución
- CI #7 aprobada en 545bc4f: https://github.com/mstempler/fde-microcreditos11/actions/runs/50312557472
- Windows local: nueve pruebas de seguridad y una de MemorySaver aprobadas.
- LLM real 18/12/2026: lectura, escritura aprobada y rechazo, con 2/2/1 llamadas.
  evidencias/pe4/llm_real.json registra response IDs, modelo, usage y traza del grafo.
  Solo casos ficticios. No es una simulación del proveedor.
- Tres prompts reales de revisión de código: bitacora_prompts_reales.json.
  Son posteriores a la primera implementación y las respuestas son acotadas.
- Google Docs informó tres páginas en Word Count, sin exportar PDF.
- Última CI y commit: consultar PR #3 para la revisión final.

## Recomendación
GO técnico para revisión interna de PE4 una vez que la CI del commit final quede
aprobada. Los cinco bloques tienen evidencia enlazada; no equivale a nota garantizada del docente.
No se realiza entrega académica, merge ni exportación PDF sin autorización.

## Límites
Prototipo local con datos ficticios y decisiones humanas simuladas.
No hay identidad de red verificada ni auditoría inviolable.
PE5 requiere autenticación, ACL por caso, concurrencia optimista y adaptador legacy.
Las sesiones LLM son pruebas funcionales, no una medición estadística.
El caso adaptativo usa recuperación PE3 real en CI y LLM/MCP locales. Cada
consulta remota queda correlacionada con su resultado y run_id de procedencia.
Ver ADR-PE4-PERSISTENCIA.md y PE4-ALCANCE-ENTERPRISE.md para límites explícitos.
