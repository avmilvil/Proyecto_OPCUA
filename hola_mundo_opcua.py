import asyncio
from asyncua import Server

async def main():
    server = Server()
    await server.init()
    server.set_endpoint("opc.tcp://0.0.0.0:4840/freeopcua/server/")
    idx = await server.register_namespace("http://pegatron.com/holamundo")
    obj = await server.nodes.objects.add_object(idx, "Prueba")
    var = await obj.add_variable(idx, "Mensaje", "Hola Mundo OPC UA")

    async with server:
        print("Servidor Hola Mundo activo en opc.tcp://localhost:4840/freeopcua/server/")
        while True:
            await asyncio.sleep(1)

asyncio.run(main())