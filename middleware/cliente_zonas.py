import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from asyncua import Client
from config import ZONAS
import logica_alarmas as la
import logging
logging.getLogger("asyncua").setLevel(logging.CRITICAL)

# Se ejecuta cada vez que cambia una variable evento DataChange
class ManejadorZona:
    def __init__(self, historial, zona, nombres_por_nodeid):
        self.historial = historial
        self.zona = zona
        self.nombres = nombres_por_nodeid

    def datachange_notification(self, node, val, data):
        variable = self.nombres.get(node.nodeid.Identifier)
        if variable is None:
            return
        if variable == "Zona_Activa":
            if val is False:
                la.vaciar_zona(self.historial,self.zona)
                print (f"[Middleware] {self.zona} | Zona_Activa=False pasando historial vaciado")
        la.registrar_lectura(self.historial, self.zona, variable, val)
        print(f"[Middleware] {self.zona} | {variable} = {val}")


async def conectar_zona(historial, nombre, cfg):
    puerto = cfg["endpoint"].split(":")[2].strip("/")
    url = f"opc.tcp://localhost:{puerto}/"

    nodos = {cfg["nodo_activa"]: "Zona_Activa"}
    for var, datos in cfg["sensores"].items():
        nodos[datos["node_id"]] = var

    while True:  # reintenta si la zona aun no esta arriba o se cae
        try:
            async with Client(url=url) as client:
                idx = await client.get_namespace_index(cfg["namespace_uri"])
                sub = await client.create_subscription(500, ManejadorZona(historial, nombre, nodos))
                for node_id in nodos:
                    await sub.subscribe_data_change(client.get_node(f"ns={idx};i={node_id}"))
                print(f"[Middleware] Suscrito a {nombre} en {url} (ns={idx})")
                while True:
                    await asyncio.sleep(2)
                    await client.check_connection()
        except Exception as e:
            la.vaciar_zona(historial, nombre)
            error = str(e) or type(e).__name__
            print(f"[Middleware] {nombre} no disponible ({error}). Reintentando en 3 s...")
            await asyncio.sleep(3)

#Pasa el historial 
async def iniciar_cliente(historial):
    await asyncio.gather(*(conectar_zona(historial, n, c) for n, c in ZONAS.items()))
    
async def main():
    historial = la.crear_historial()

    async def mostrar():
        while True:
            await asyncio.sleep(6)
            r = la.calcular(historial)
            print("\n[Middleware]   Resultado de calcular:")
            for zona in ZONAS:
                print(f"  {zona}: {r[zona]['Estado_Alarma']} | {r[zona]['Mensaje_Alerta']}")
            print(f"  Planta_Global: {r['Planta_Global']}\n")

    await asyncio.gather(iniciar_cliente(historial), mostrar())

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass