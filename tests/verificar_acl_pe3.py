from src.rag.busqueda import buscar

CASOS = {
    "gestor": {"D01", "D02", "D03"},
    "supervisor": {"D01", "D02", "D03", "D04", "D05", "D06"},
    "compliance": {"D01", "D02", "D03", "D04", "D06"},
    "direccion": {"D01", "D02", "D03", "D05"},
}

CONSULTAS = (
    "auditoría AC-17",
    "segmento SEG-X9",
    "excepciones de contacto",
    "mora de 15 días",
)

total = 0

for rol, permitidos in CASOS.items():
    for consulta in CONSULTAS:
        for modo in ("vectorial", "hibrido"):
            resultados = buscar(consulta, rol, k=18, modo=modo)

            for resultado in resultados:
                assert resultado["documento"] in permitidos, (
                    f"FUGA ACL: {rol} recibió {resultado['documento']}"
                )

            total += 1

for rol in ("gestor", "supervisor", "compliance", "direccion"):
    resultados = buscar("auditoría AC-17", rol, k=18)
    docs = {r["documento"] for r in resultados}
    assert ("D04" in docs) == (rol in ("supervisor", "compliance"))

for rol in ("gestor", "supervisor", "compliance", "direccion"):
    resultados = buscar("segmento SEG-X9", rol, k=18)
    docs = {r["documento"] for r in resultados}
    assert ("D05" in docs) == (rol in ("supervisor", "direccion"))

try:
    buscar("auditoría AC-17", "invitado")
except PermissionError:
    pass
else:
    raise AssertionError("Se aceptó un rol desconocido")

print(f"ACL OK | {total} búsquedas verificadas")
print("Roles restringidos: OK")
print("Rol desconocido: RECHAZADO")