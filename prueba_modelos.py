
import asyncio
from pathlib import Path
from datetime import datetime, timezone

from asyncua import Server, ua


BASE_DIR = Path(__file__).resolve().parent
XML_DIR = BASE_DIR / "xml"

DI = XML_DIR / "opcua_di_1.05.0_2025_11_15.xml"
PADIM = XML_DIR / "opcua_process automation devices - padim_1.02.0_2025_11_10.xml"


async def registrar_core(server):
    core_uri = "http://opcfoundation.org/UA/"

    metadatos = await server.nodes.namespaces.get_children()
    metadata_core = None

    for nodo in metadatos:
        nombre = await nodo.read_browse_name()

        if nombre.Name == core_uri:
            metadata_core = nodo
            break

    if metadata_core is None:
        idx = await server.register_namespace(core_uri)

        metadata_core = await server.nodes.namespaces.add_object(
            idx,
            ua.QualifiedName(core_uri, 0),
            ua.ObjectIds.NamespaceMetadataType
        )

    await (await metadata_core.get_child("NamespaceUri")).write_value(
        core_uri, ua.VariantType.String
    )

    await (await metadata_core.get_child("NamespaceVersion")).write_value(
        "1.05.07", ua.VariantType.String
    )

    await (await metadata_core.get_child("NamespacePublicationDate")).write_value(
        datetime(2026, 7, 30, tzinfo=timezone.utc)
    )

    await (await metadata_core.get_child("IsNamespaceSubset")).write_value(
        True, ua.VariantType.Boolean
    )

    print("Core: metadatos registrados")


async def main():
    server = Server()
    await server.init()

    print("\n--- PRUEBA DE MODELOS OPC UA ---")

    try:
        await registrar_core(server)

        await server.import_xml(str(DI))
        print("DI: IMPORTADO CORRECTAMENTE")

        await server.import_xml(str(PADIM))
        print("PA-DIM: IMPORTADO CORRECTAMENTE")

        print("\n¡AMBOS MODELOS SE HAN IMPORTADO!")

    except Exception as error:
        print(f"\nERROR: {type(error).__name__}")
        print(error)


if __name__ == "__main__":
    asyncio.run(main())
