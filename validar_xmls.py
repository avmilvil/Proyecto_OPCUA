import asyncio
import xml.etree.ElementTree as ET
from pathlib import Path
from asyncua import Server
from config import ZONAS, RUTA_XML_PLANTA, NAMESPACE_PLANTA

NS_MAP = {"ns": "http://opcfoundation.org/UA/2011/03/UANodeSet.xsd"}


def validar_estructura_xml(ruta_xml: Path):
    path = Path(ruta_xml)
    assert path.exists(), f"ERROR: No existe el archivo {path}"

    tree = ET.parse(path)
    root = tree.getroot()

    uris = [elem.text.strip() for elem in root.findall("./ns:NamespaceUris/ns:Uri", NS_MAP) if elem.text]
    assert NAMESPACE_PLANTA in uris, f"ERROR: Falta el namespace {NAMESPACE_PLANTA} en <NamespaceUris>"

    req_models = [
        req.attrib.get("ModelUri")
        for req in root.findall("./ns:Models/ns:Model/ns:RequiredModel", NS_MAP)
    ]
    print(f"XML bien formado | NamespaceUris: {uris} | RequiredModels: {req_models}")

    # Recoger todos los NodeId y BrowseName definidos en el XML
    nodos_xml = {}
    for tag in ("UAObject", "UAVariable", "UAMethod", "UAObjectType", "UAVariableType", "UAReferenceType", "UADataType"):
        for elem in root.findall(f"./ns:{tag}", NS_MAP):
            nid = elem.attrib.get("NodeId")
            bname = elem.attrib.get("BrowseName", "")
            assert nid not in nodos_xml, f"ERROR: NodeId duplicado en XML: {nid}"
            nodos_xml[nid] = (tag, bname)

    print(f"Total nodos definidos en el XML sin duplicados: {len(nodos_xml)}")
    return nodos_xml


async def probar_carga_asyncua(ruta_xml: Path):
    server = Server()
    await server.init()
    try:
        nodos_cargados = await server.import_xml(str(ruta_xml))
        idx = await server.get_namespace_index(NAMESPACE_PLANTA)
        print(f"Importación directa en asyncua OK ({len(nodos_cargados)} nodos) | ns={idx}")
    except Exception as exc:
        print(f"AVISO import_xml directo en asyncua: {type(exc).__name__}: {exc}")


def main():
    nodos_xml = validar_estructura_xml(RUTA_XML_PLANTA)

    for nombre_zona, cfg in ZONAS.items():
        print(f"\n=== {nombre_zona} ===")
        if "nodo_zona" in cfg:
            nid_zona = f"ns=1;i={cfg['nodo_zona']}"
            assert nid_zona in nodos_xml, f"ERROR: Falta {nid_zona} ({nombre_zona}) en el XML"
            print(f"  - {nid_zona} -> {nodos_xml[nid_zona][1]} ({nodos_xml[nid_zona][0]})")

        nid_act = f"ns=1;i={cfg['nodo_activa']}"
        assert nid_act in nodos_xml, f"ERROR: Falta {nid_act} (Zona_Activa) en el XML"
        print(f"  - {nid_act} -> {nodos_xml[nid_act][1]} ({nodos_xml[nid_act][0]})")

        for nombre_sensor, datos in cfg["sensores"].items():
            nid_s = f"ns=1;i={datos['node_id']}"
            assert nid_s in nodos_xml, f"ERROR: Falta {nid_s} ({nombre_sensor}) en el XML"
            print(f"  - {nid_s} -> {nodos_xml[nid_s][1]} ({nodos_xml[nid_s][0]})")

    asyncio.run(probar_carga_asyncua(RUTA_XML_PLANTA))
    print("\nVALIDACIÓN COMPLETADA.")


if __name__ == "__main__":
    main()