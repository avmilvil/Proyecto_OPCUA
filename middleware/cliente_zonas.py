import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
MW_DIR = Path(__file__).resolve().parent
sys.path.extend([str(ROOT_DIR), str(MW_DIR)])

from asyncua import Client
from config import ZONAS
import logica_alarmas as la
import logging
logging.getLogger("asyncua").setLevel(logging.CRITICAL)


def ahora():
    return datetime.now(timezone.utc).isoformat()

def crear_estado_zonas():
    # Inicializa la estructura de seguimiento de conexion y disponibilidad por zona
    return {
        nombre: {
            "conectada": False, "activa": False, "ultima_actualizacion": None, "error": None,
        }
        for nombre in ZONAS
    }


def actualizar_estado(estado_zonas, zona, **cambios):
    # Actualiza campos del estado de una zona y registra la hora del cambio
    estado_zonas[zona].update(cambios)
    estado_zonas[zona]["ultima_actualizacion"] = ahora()

def formatear_error(exc):
    # Formatea tipo y detalle de excepcion para facilitar el diagnostico de fallos
    detalle = str(exc).strip()
    if detalle:
        return f"{type(exc).__name__}: {detalle}"
    return type(exc).__name__


class ManejadorZona:
    # Gestiona las notificaciones DataChange recibidas desde un servidor de zona
    def __init__(self, historial, zona, nombres_por_nodeid, estado_zonas):
        self.historial = historial
        self.zona = zona
        self.nombres = nombres_por_nodeid
        self.estado_zonas = estado_zonas

    def datachange_notification(self, node, val, data):
        variable = self.nombres.get(node.nodeid.Identifier)
        if variable is None:
            return

        actualizar_estado(self.estado_zonas, self.zona, conectada=True, error=None)

        if variable == "Zona_Activa":
            activa = bool(val)
            actualizar_estado(self.estado_zonas, self.zona, activa=activa)
            if not activa:
                la.vaciar_zona(self.historial, self.zona)
                print(f"[Middleware] {self.zona} | Zona_Activa=False (historial vaciado)")
            else:
                print(f"[Middleware] {self.zona} | Zona_Activa=True")
            return

        # Ignora lecturas de sensores si la zona no esta operativa
        if not self.estado_zonas[self.zona]["activa"]:
            return

        la.registrar_lectura(self.historial, self.zona, variable, val)
        print(f"[Middleware] {self.zona} | {variable} = {val}")


async def conectar_zona(historial, nombre, cfg, estado_zonas):
    # Mantiene la conexion, suscripcion y supervision de una zona de forma independiente
    puerto = cfg["endpoint"].split(":")[2].strip("/")
    url = f"opc.tcp://localhost:{puerto}/"

    nodos = {cfg["nodo_activa"]: "Zona_Activa"}
    for var, datos in cfg["sensores"].items():
        nodos[datos["node_id"]] = var

    while True:
        try:
            async with Client(url=url) as client:
                idx = await client.get_namespace_index(cfg["namespace_uri"])
                nodo_activa = client.get_node(f"ns={idx};i={cfg['nodo_activa']}")
                activa_inicial = bool(await nodo_activa.read_value())

                if not activa_inicial:
                    la.vaciar_zona(historial, nombre)

                actualizar_estado(
                    estado_zonas, nombre, conectada=True, activa=activa_inicial, error=None
                )

                manejador = ManejadorZona(historial, nombre, nodos, estado_zonas)
                sub = await client.create_subscription(500, manejador)
                for node_id in nodos:
                    await sub.subscribe_data_change(client.get_node(f"ns={idx};i={node_id}"))

                print(f"[Middleware] Suscrito a {nombre} en {url} (ns={idx})")

                while True:
                    await asyncio.sleep(2)
                    await client.check_connection()
                    activa = bool(await nodo_activa.read_value())

                    if not activa:
                        if estado_zonas[nombre]["activa"]:
                            la.vaciar_zona(historial, nombre)
                        actualizar_estado(
                            estado_zonas, nombre, conectada=True, activa=False, error=None
                        )
                    elif not estado_zonas[nombre]["activa"]:
                        actualizar_estado(
                            estado_zonas, nombre, conectada=True, activa=True, error=None
                        )

        except Exception as e:
            detalle_error = formatear_error(e)
            la.vaciar_zona(historial, nombre)
            actualizar_estado(
                estado_zonas, nombre, conectada=False, activa=False, error=detalle_error
            )
            print(
                f"[Middleware] {nombre} no disponible ({detalle_error}). Reintentando en 3 s..."
            )
            await asyncio.sleep(3)


async def iniciar_cliente(historial, estado_zonas=None):
    # Ejecuta en paralelo la tarea de conexion para todas las zonas configuradas
    if estado_zonas is None:
        estado_zonas = crear_estado_zonas()
    await asyncio.gather(
        *(conectar_zona(historial, n, c, estado_zonas) for n, c in ZONAS.items())
    )


async def main():
    # Permite ejecutar el cliente de forma aislada mostrando estados y alarmas por consola
    historial = la.crear_historial()
    estado_zonas = crear_estado_zonas()

    async def mostrar():
        while True:
            await asyncio.sleep(6)
            r = la.calcular(historial)
            print("\n[Middleware] Estado de zonas:")
            for zona, estado in estado_zonas.items():
                print(
                    f"  {zona}: Conectada={estado['conectada']} | "
                    f"Activa={estado['activa']} | Error={estado['error']}"
                )
            print("[Middleware] Resultado de alarmas:")
            for zona in ZONAS:
                print(f"  {zona}: {r[zona]['Estado_Alarma']} | {r[zona]['Mensaje_Alerta']}")
            print(f"  Planta_Global: {r['Planta_Global']}\n")

    await asyncio.gather(iniciar_cliente(historial, estado_zonas), mostrar())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass