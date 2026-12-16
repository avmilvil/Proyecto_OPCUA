import asyncio
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
MW_DIR = Path(__file__).resolve().parent
sys.path.extend([str(ROOT_DIR), str(MW_DIR)])

from asyncua import Client
from config import ZONAS
import logica_alarmas as la

logging.getLogger("asyncua").setLevel(logging.CRITICAL)


def ahora():
    return datetime.now(timezone.utc).isoformat()


def crear_estado_zonas():
    return {
        nombre: {
            "conectada": False,
            "activa": False,
            "ultima_actualizacion": None,
            "error": None,
        }
        for nombre in ZONAS
    }


def actualizar_estado(estado_zonas, zona, **cambios):
    estado_zonas[zona].update(cambios)
    estado_zonas[zona]["ultima_actualizacion"] = ahora()


def formatear_error(exc):
    detalle = str(exc).strip()
    return f"{type(exc).__name__}: {detalle}" if detalle else type(exc).__name__


class ManejadorZona:
    def __init__(self, historial, alarmas, zona, nombres_por_nodeid, estado_zonas, evaluar=True):
        self.historial = historial
        self.alarmas = alarmas
        self.zona = zona
        self.nombres = nombres_por_nodeid
        self.estado_zonas = estado_zonas
        # evaluar=False: solo registra lecturas; la evaluación de alarmas (y la
        # emisión de eventos OPC UA) la hace el servidor middleware en su ciclo.
        self.evaluar = evaluar

    def datachange_notification(self, node, val, data):
        variable = self.nombres.get(node.nodeid.Identifier)
        if variable is None:
            return

        actualizar_estado(self.estado_zonas, self.zona, conectada=True, error=None)

        if variable == "Zona_Activa":
            activa = bool(val)
            actualizar_estado(self.estado_zonas, self.zona, activa=activa)
            if not activa:
                la.vaciar_zona(self.historial, self.zona, self.alarmas)
                print(f"[Middleware] {self.zona} | Zona_Activa=False (historial vaciado)")
            else:
                print(f"[Middleware] {self.zona} | Zona_Activa=True")
            return

        if not self.estado_zonas[self.zona]["activa"]:
            return

        if not self.evaluar:
            la.registrar_lectura(self.historial, self.zona, variable, val)
            return

        evento = la.procesar_lectura(self.historial, self.alarmas, self.zona, variable, val)
        print(f"[Middleware] {self.zona} | {variable} = {val}")
        if evento is not None:
            print(f"[Middleware][EVENTO] {evento['ConditionName']} -> {evento['Message']}")


async def conectar_zona(historial, alarmas, nombre, cfg, estado_zonas, evaluar=True):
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
                    la.vaciar_zona(historial, nombre, alarmas)

                actualizar_estado(
                    estado_zonas, nombre, conectada=True, activa=activa_inicial, error=None
                )

                manejador = ManejadorZona(historial, alarmas, nombre, nodos, estado_zonas, evaluar)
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
                            la.vaciar_zona(historial, nombre, alarmas)
                        actualizar_estado(
                            estado_zonas, nombre, conectada=True, activa=False, error=None
                        )
                    elif not estado_zonas[nombre]["activa"]:
                        actualizar_estado(
                            estado_zonas, nombre, conectada=True, activa=True, error=None
                        )

        except Exception as e:
            detalle_error = formatear_error(e)
            la.vaciar_zona(historial, nombre, alarmas)
            actualizar_estado(
                estado_zonas, nombre, conectada=False, activa=False, error=detalle_error
            )
            print(f"[Middleware] {nombre} no disponible ({detalle_error}). Reintentando en 3 s...")
            await asyncio.sleep(3)


async def iniciar_cliente(historial, estado_zonas=None, alarmas=None, evaluar=True):
    if estado_zonas is None:
        estado_zonas = crear_estado_zonas()
    if alarmas is None:
        alarmas = la.crear_alarmas()

    await asyncio.gather(
        *(
            conectar_zona(historial, alarmas, n, c, estado_zonas, evaluar)
            for n, c in ZONAS.items()
        )
    )


async def main():
    historial = la.crear_historial()
    alarmas = la.crear_alarmas()
    estado_zonas = crear_estado_zonas()

    async def mostrar():
        while True:
            await asyncio.sleep(6)
            r = la.calcular(historial, alarmas)
            print("\n[Middleware] Estado de zonas:")
            for zona, estado in estado_zonas.items():
                print(
                    f"  {zona}: Conectada={estado['conectada']} | "
                    f"Activa={estado['activa']} | Error={estado['error']}"
                )
            print("[Middleware] Alarmas activas por zona:")
            for zona in ZONAS:
                print(f"  {zona}: {r[zona]['Alarmas_Activas']}")
            print(f"  Planta_Global: {r['Planta_Global']}\n")

    await asyncio.gather(iniciar_cliente(historial, estado_zonas, alarmas), mostrar())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass