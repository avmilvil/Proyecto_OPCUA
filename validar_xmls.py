import asyncio
from asyncua import Server
from config import ZONAS

async def validar_todo():
    uris_vistas = set()

    for nombre_zona, cfg in ZONAS.items():
        server = Server()
        await server.init()

        # 1. Validación de sintaxis (import_xml)
        nodos = await server.import_xml(cfg["ruta_xml"])

        # 2. Revisión de Namespace único
        uri = cfg["namespace_uri"]
        assert uri not in uris_vistas, f"ERROR: URI duplicada -> {uri}"
        uris_vistas.add(uri)
        idx = await server.get_namespace_index(uri)

        print(f"\n=== {nombre_zona} ===")
        print(f"XML OK ({len(nodos)} nodos) | URI única: {uri} (ns={idx})")

        # 3. Comprobación de NodeIds y tipos de datos
        nodo_activa = server.get_node(f"ns={idx};i={cfg['nodo_activa']}")
        bname_act = (await nodo_activa.read_browse_name()).Name
        dtype_act = (await nodo_activa.read_data_type_as_variant_type()).name
        assert dtype_act == "Boolean", f"ERROR: {bname_act} debería ser Boolean y es {dtype_act}"
        print(f"  - ns={idx};i={cfg['nodo_activa']} | {bname_act} | Tipo: {dtype_act}")

        for nombre_sensor, datos in cfg["sensores"].items():
            nid = datos["node_id"]
            nodo = server.get_node(f"ns={idx};i={nid}")
            bname = (await nodo.read_browse_name()).Name
            dtype = (await nodo.read_data_type_as_variant_type()).name
            assert dtype == "Double", f"ERROR: {bname} debería ser Double y es {dtype}"
            print(f"  - ns={idx};i={nid} | {bname} | Tipo: {dtype}")

    print("\nVALIDACIÓN COMPLETA: Los 3 XML son válidos y compatibles entre sí.")

asyncio.run(validar_todo())