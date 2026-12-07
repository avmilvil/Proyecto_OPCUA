"""Valida el XML unificado: que asyncua lo importa y que los nodos de config.py existen.

Ejecutar desde la carpeta raiz del proyecto (donde esta config.py):
    python validar_xml_unificado.py
No necesita que haya nada mas en marcha.
"""
import asyncio
from asyncua import Server
from config import ZONAS

RUTA_XML = "xml/planta_pegatron.xml"


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        print(f"[OK]    {nombre} | {detalle}")
    else:
        print(f"[FALLO] {nombre} | {detalle}")


async def main():
    server = Server()
    await server.init()
    server.set_endpoint("opc.tcp://0.0.0.0:4899/")  # puerto libre, solo para esta validacion

    # 1. Importar el XML
    try:
        nodos = await server.import_xml(RUTA_XML)
    except Exception as e:
        comprobar("Importar " + RUTA_XML, False, str(e))
        return
    comprobar("Importar " + RUTA_XML, True, f"{len(nodos)} nodos importados")

    async with server:
        # 2. Cada zona: namespace, nombre y tipo de sus nodos
        for nombre, cfg in ZONAS.items():
            try:
                idx = await server.get_namespace_index(cfg["namespace_uri"])
            except Exception:
                comprobar(nombre + " namespace", False, cfg["namespace_uri"] + " no existe en el XML")
                continue
            comprobar(nombre + " namespace", True, f"{cfg['namespace_uri']} -> ns={idx}")

            # Zona_Activa: Boolean
            nodo = server.get_node(f"ns={idx};i={cfg['nodo_activa']}")
            nombre_nodo = (await nodo.read_browse_name()).Name
            valor = await nodo.read_value()
            correcto = nombre_nodo == "Zona_Activa" and isinstance(valor, bool)
            comprobar(nombre + " nodo " + str(cfg["nodo_activa"]), correcto, f"{nombre_nodo} = {valor} (Boolean)")

            # Sensores: Double
            for variable, datos in cfg["sensores"].items():
                nodo = server.get_node(f"ns={idx};i={datos['node_id']}")
                nombre_nodo = (await nodo.read_browse_name()).Name
                valor = await nodo.read_value()
                correcto = nombre_nodo == variable and isinstance(valor, float)
                comprobar(nombre + " nodo " + str(datos["node_id"]), correcto, f"{nombre_nodo} = {valor} (Double)")


if __name__ == "__main__":
    asyncio.run(main())
