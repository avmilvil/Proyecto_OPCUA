
import asyncio
from asyncua import Server


async def main():
    server = Server()
    await server.init()

    print("\n=== METADATOS DE MODELOS REGISTRADOS ===")

    namespaces = await server.nodes.namespaces.get_children()

    for nodo in namespaces:
        try:
            uri = await (await nodo.get_child("NamespaceUri")).read_value()
            version = await (await nodo.get_child("NamespaceVersion")).read_value()
            fecha = await (
                await nodo.get_child("NamespacePublicationDate")
            ).read_value()

            print(f"\nURI: {uri}")
            print(f"Versión: {version}")
            print(f"Fecha: {fecha}")

        except Exception:
            continue

    print("\n=== FIN DEL DIAGNÓSTICO ===")

    await server.stop()


if __name__ == "__main__":
    asyncio.run(main())
