
import asyncio
from asyncua import Server
from config import ZONAS

RUTA_XML = "xml/planta_pegatron_companion.xml"
RUTA_XML1 = "xml/Opc.Ua.NodeSet2.xml"
RUTA_XML2 = "xml/opcua_machinery_1.04.2_2026_11_02.xml"
RUTA_XML3 = "xml/opcua_irdi_1.02.0_2025_11_10.xml"
RUTA_XML4 = "xml/opcua_di_1.05.0_2025_11_15.xml"
RUTA_XML5 = "xml/opcua_process automation devices - padim_1.02.0_2025_11_10.xml"
RUTA_XML6 = "xml/Opc.Ua.IA.NodeSet2.xml"


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        print(f"[OK]    {nombre} | {detalle}")
    else:
        print(f"[FALLO] {nombre} | {detalle}")


async def main():
    server = Server()
    await server.init()

        # Diagnóstico de namespaces registrados
    namespace_array = await server.get_namespace_array()

    print("\nNamespaces registrados:")
    for indice, uri in enumerate(namespace_array):
        print(f"  ns={indice} -> {uri}")

    server.set_endpoint("opc.tcp://0.0.0.0:4899/")

    # Modelos que vamos a importar
    modelos = [
        ("CORE", RUTA_XML1),
        ("MACHINERY", RUTA_XML2),
        ("IRDI", RUTA_XML3),
        ("DI", RUTA_XML4),
        ("PA-DIM", RUTA_XML5),
        ("IA", RUTA_XML6),
        ("PEGATRON", RUTA_XML),
    ]

    try:
        # 1. Importar los modelos
        for nombre, ruta in modelos:
            print(f"\nImportando {nombre}...")

            try:
                nodos = await server.import_xml(ruta)
                print(f"[OK] {nombre}: {len(nodos)} nodos importados")

            except Exception as e:
                print(f"[FALLO] {nombre}")
                print(f"Error: {repr(e)}")
                return

        print("\nTODOS LOS MODELOS SE HAN IMPORTADO CORRECTAMENTE")

        # 2. Comprobar las zonas
        for nombre, cfg in ZONAS.items():

            idx = await server.get_namespace_index(cfg["namespace_uri"])

            comprobar(
                nombre + " namespace",
                idx is not None,
                f"{cfg['namespace_uri']} -> ns={idx}"
            )

            # Comprobar Zona_Activa
            nodo = server.get_node(f"ns={idx};i={cfg['nodo_activa']}")

            nombre_nodo = (await nodo.read_browse_name()).Name
            valor = await nodo.read_value()

            correcto = nombre_nodo == "Zona_Activa" and isinstance(valor, bool)

            comprobar(
                nombre + " Zona_Activa",
                correcto,
                f"{nombre_nodo} = {valor}"
            )

            # Comprobar sensores
            for variable, datos in cfg["sensores"].items():

                nodo = server.get_node(
                    f"ns={idx};i={datos['node_id']}"
                )

                nombre_nodo = (await nodo.read_browse_name()).Name
                valor = await nodo.read_value()

                correcto = nombre_nodo == variable and isinstance(valor, float)

                comprobar(
                    nombre + " " + variable,
                    correcto,
                    f"{nombre_nodo} = {valor}"
                )

    finally:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(main())