import asyncio
from asyncua import Server

async def main():
    server = Server()
    await server.init()

    # 1. Cargar el XML
    nodos = await server.import_xml("zona3_.xml")
    print(f"XML cargado correctamente. Nodos importados: {len(nodos)}")

    # 2. Comprobar qué índice de Namespace le asignó asyncua
    idx = await server.get_namespace_index("http://pegatron.com/zona3")
    print(f"Namespace asignado: ns={idx}")

    # 3. Leer los valores iniciales de los 3 sensores
    temp = server.get_node(f"ns={idx};i=1101")
    activa = server.get_node(f"ns={idx};i=1102")
    humedad = server.get_node(f"ns={idx};i=1103")

    print("Temperatura_Testing:", await temp.read_value())
    print("Zona_Activa:", await activa.read_value())
    print("Humedad_Testing:", await humedad.read_value())

asyncio.run(main())