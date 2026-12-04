from src.rag.busqueda import buscar

CASOS = [
    ("Q01", "gestor", "prioridad para mora de 15 días", "D01", "MOR-01"),
    ("Q02", "gestor", "cuándo está prohibido contactar", "D02", "RES-01"),
    ("Q03", "gestor", "canales permitidos de comunicación", "D03", "CAN-01"),
    ("Q04", "gestor", "campos obligatorios del registro", "D01", "REG-01"),
    ("Q05", "gestor", "qué hacer tras un contacto fallido", "D03", "CAN-03"),
    ("Q06", "gestor", "contactar un caso bloqueado", "D02", "RES-03"),
    ("Q09", "supervisor", "hallazgo auditoría AC-17", "D04", "AUD-17"),
    ("Q10", "direccion", "estrategia segmento SEG-X9", "D05", "EST-X9"),
]

for k in (1, 3):
    print(f"\nRECALL@{k}")
    for modo in ("vectorial", "hibrido"):
        aciertos = 0
        for _, rol, pregunta, documento, seccion in CASOS:
            resultados = buscar(pregunta, rol, k=k, modo=modo)
            aciertos += any(
                r["documento"] == documento
                and r["seccion"] == seccion
                for r in resultados
            )
        print(f"{modo}: {aciertos}/{len(CASOS)}")

print("\nCOMPARACIÓN POR PREGUNTA — TOP 1")
for codigo, rol, pregunta, documento, seccion in CASOS:
    resultados = {}
    for modo in ("vectorial", "hibrido"):
        top = buscar(pregunta, rol, k=1, modo=modo)
        resultados[modo] = (
            top[0]["documento"],
            top[0]["seccion"],
        ) if top else None

    esperado = (documento, seccion)
    mejora = resultados["vectorial"] != esperado and (
        resultados["hibrido"] == esperado
    )
    print(
        f"{codigo} | esperado={esperado} | "
        f"vector={resultados['vectorial']} | "
        f"hibrido={resultados['hibrido']} | "
        f"MEJORA={mejora}"
    )
print("\nEVIDENCIA POR SECCIÓN - TOP 3")
for codigo, rol, pregunta, documento, seccion in CASOS:
    if codigo in ("Q05", "Q06"):
        for modo in ("vectorial", "hibrido"):
            ids = [
                item["fragmento_id"]
                for item in buscar(pregunta, rol, k=3, modo=modo)
            ]
            esperado = f"{documento}-{seccion}"
            posicion = ids.index(esperado) + 1 if esperado in ids else None
            print(f"{codigo} {modo} esperado={esperado} ranking={ids} posición={posicion}")
