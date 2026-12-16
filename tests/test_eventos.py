"""PRUEBA 5: el servidor middleware (4840) emite eventos OPC UA."""
import asyncio

from asyncua import Client, ua
from utilidades import ZONAS, arrancar_zonas, comprobar, ejecutar
import middleware.servidor_middleware
from config import MIDDLEWARE

Z1 = "Zona1_Soldadura_SMT"


class Receptor:
    def __init__(self):
        self.eventos = []

    def event_notification(self, event):
        self.eventos.append(event)
        print(f"[Cliente] Evento: {event.SourceName} | {event.Severity} | {event.Message.Text}")


async def main():
    zonas = await arrancar_zonas()
    middleware = asyncio.create_task(middleware.servidor_middleware.main())
    await asyncio.sleep(4)

    url = MIDDLEWARE["endpoint"].replace("0.0.0.0", "localhost")
    async with Client(url) as cliente:
        idx = await cliente.get_namespace_index(MIDDLEWARE["namespace_uri"])
        receptor = Receptor()
        suscripcion = await cliente.create_subscription(500, receptor)
        nodo_zona = cliente.get_node(ua.NodeId(ZONAS[Z1]["nodo_zona"], idx))
        await suscripcion.subscribe_events(nodo_zona, ua.ObjectIds.ExclusiveLimitAlarmType)

        zonas[Z1].valores["Temperatura_SMT"] = 42.0
        await comprobar("Llega un evento de temperatura alta",
                        lambda: any("alta" in e.Message.Text for e in receptor.eventos))
        await comprobar("El evento lleva SourceName y Severity 700",
                        lambda: any(e.SourceName == Z1 and e.Severity == 700 for e in receptor.eventos))

        zonas[Z1].valores["Temperatura_SMT"] = 24.0
        await comprobar("Llega un evento de vuelta a la normalidad",
                        lambda: any("normalidad" in e.Message.Text for e in receptor.eventos))

    middleware.cancel()
    await asyncio.gather(middleware, return_exceptions=True)
    for zona in zonas.values():
        await zona.apagar()

ejecutar(main)
