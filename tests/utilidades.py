"""Código común de los tests: zonas simuladas, espera y comprobación."""
import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))
sys.path.append(str(ROOT_DIR / "middleware"))

from asyncua import Server, ua
from config import ZONAS
import logica_alarmas as la
from cliente_zonas import iniciar_cliente, crear_estado_zonas
from servidor_middleware import PADIM_STUB_XML

fallos = []


def valor_normal(zona, variable):
    #Punto medio
    limites = la.UMBRALES[zona][variable]
    return (limites["min"] + limites["max"]) / 2


class ZonaSimulada:
    def __init__(self, nombre):
        self.nombre = nombre
        self.cfg = ZONAS[nombre]
        self.valores = {v: valor_normal(nombre, v) for v in self.cfg["sensores"]}

    async def arrancar(self):
        self.server = Server()
        await self.server.init()
        self.server.set_endpoint(self.cfg["endpoint"])
        await self.server.import_xml(xmlstring=PADIM_STUB_XML)  # el XML unificado necesita PA-DIM
        await self.server.import_xml(self.cfg["ruta_xml"])
        self.idx = await self.server.get_namespace_index(self.cfg["namespace_uri"])
        await self.server.start()
        await self.activar(True)
        self.tarea = asyncio.create_task(self._publicar())

    def _nodo(self, node_id):
        return self.server.get_node(ua.NodeId(node_id, self.idx))

    async def _publicar(self):
        contador = 0
        while True:
            contador += 1
            # variación mínima: OPC UA solo notifica al suscriptor si el valor cambia
            ruido = 0.01 * (contador % 2)
            for var, datos in self.cfg["sensores"].items():
                await self._nodo(datos["node_id"]).write_value(
                    ua.Variant(float(self.valores[var] + ruido), ua.VariantType.Double))
            await asyncio.sleep(0.6)

    async def activar(self, activa):
        await self._nodo(self.cfg["nodo_activa"]).write_value(
            ua.Variant(activa, ua.VariantType.Boolean))

    async def apagar(self):
        self.tarea.cancel()
        await self.server.stop()


async def arrancar_zonas():
    zonas = {n: ZonaSimulada(n) for n in ZONAS}
    for zona in zonas.values():
        await zona.arrancar()
    return zonas


async def esperar(condicion, segundos=20):
    #Espera hasta que se cumpla la condición y Devuelve False si se agota el tiempo
    for _ in range(int(segundos / 0.2)):
        if condicion():
            return True
        await asyncio.sleep(0.2)
    return False


async def comprobar(texto, condicion, segundos=20):
    ok = await esperar(condicion, segundos)
    print(f"\n>>> {'OK   ' if ok else 'FALLO'} | {texto}\n")
    if not ok:
        fallos.append(texto)


class Entorno:
    #3 zonas simuladas + cliente del middleware + lógica de alarmas
    async def __aenter__(self):
        self.historial = la.crear_historial()
        self.alarmas = la.crear_alarmas()
        self.estado = crear_estado_zonas()
        self.zonas = await arrancar_zonas()
        self.cliente = asyncio.create_task(
            iniciar_cliente(self.historial, self.estado, self.alarmas))
        return self

    def resumen(self):
        return la.calcular(self.historial, self.alarmas)

    def ventana_llena(self):
        return all(len(l) == la.N_LECTURAS for z in self.historial.values() for l in z.values())

    async def __aexit__(self, *args):
        self.cliente.cancel()
        await asyncio.gather(self.cliente, return_exceptions=True)
        for zona in self.zonas.values():
            await zona.apagar()


def ejecutar(main):
    asyncio.run(main())
    print("RESULTADO:", "TODO CORRECTO" if not fallos else f"{len(fallos)} FALLO(S): {fallos}")
    sys.exit(1 if fallos else 0)