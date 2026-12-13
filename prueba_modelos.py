
import asyncio
import traceback
from pathlib import Path
from datetime import datetime, timezone

from asyncua import Server, ua


BASE_DIR = Path(__file__).resolve().parent
XML_DIR = BASE_DIR / "xml"

IRDI = XML_DIR / "opcua_irdi_1.02.0_2025_11_10.xml"
DI = XML_DIR / "opcua_di_1.05.0_2025_11_15.xml"
PADIM = XML_DIR / (
    "opcua_process automation devices - padim_1.02.0_2025_11_10.xml"
)


async def registrar_core(server):
    core_uri = "http://opcfoundation.org/UA/"

    nodos = await server.nodes.namespaces.get_children()
    metadata_core = None

    for nodo in nodos:
        try:
            uri = await (
                await nodo.get_child("NamespaceUri")
            ).read_value()

            if uri == core_uri:
                metadata_core = nodo
                break

        except Exception:
            continue

    if metadata_core is None:
        idx = await server.register_namespace(core_uri)

        metadata_core = await server.nodes.namespaces.add_object(
            idx,
            ua.QualifiedName(core_uri, 0),
            ua.ObjectIds.NamespaceMetadataType
        )

    await (
        await metadata_core.get_child("NamespaceUri")
    ).write_value(core_uri, ua.VariantType.String)

    await (
        await metadata_core.get_child("NamespaceVersion")
    ).write_value("1.05.07", ua.VariantType.String)

    # Fecha utilizada únicamente para esta prueba.
    await (
        await metadata_core.get_child("NamespacePublicationDate")
    ).write_value(
        datetime(2026, 7, 30, tzinfo=timezone.utc)
    )

    await (
        await metadata_core.get_child("IsNamespaceSubset")
    ).write_value(True, ua.VariantType.Boolean)

    print("Core: metadatos registrados para la prueba")


async def importar_modelo(server, ruta, nombre):
    if not ruta.is_file():
        raise FileNotFoundError(f"No se encuentra: {ruta}")

    print(f"\nImportando {nombre}...")

    await server.import_xml(str(ruta))

    print(f"{nombre}: IMPORTADO CORRECTAMENTE")


async def main():
    server = Server()
    await server.init()

    print("\n--- PRUEBA DE MODELOS OPC UA ---")

    try:
        await registrar_core(server)

        await importar_modelo(server, IRDI, "IRDI")
        await importar_modelo(server, DI, "DI")
        await importar_modelo(server, PADIM, "PA-DIM")

        print("\n¡LOS TRES MODELOS SE HAN IMPORTADO!")

    except Exception as error:
        print("\n========== ERROR ==========")
        print(f"Tipo: {type(error).__name__}")
        print(f"Mensaje: {repr(error)}")
        print("\nTraza completa:")
        traceback.print_exc()
        print("===========================\n")

    finally:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(main())
