import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
MIDDLEWARE_DIR = ROOT_DIR / "middleware"
sys.path.append(str(ROOT_DIR))
sys.path.append(str(MIDDLEWARE_DIR))

from asyncua import Server, ua
from config import ZONAS
import logica_alarmas as la
from middleware.cliente_zonas import iniciar_cliente

async def levantar_zona_normal(nombre, cfg):
    server = Server()
    await server.init()
    server.set_endpoint(cfg["endpoint"])
    await server.import_xml(cfg["ruta_xml"])
    idx = await server.get_namespace_index(cfg["namespace_uri"])

    nodo_activa = server.get_node(f"ns={idx};i={cfg['nodo_activa']}")
    sensores = {
        var: (server.get_node(f"ns={idx};i={d['node_id']}"), (d["min"] + d["max"]) / 2)
        for var, d in cfg["sensores"].items()
    }

    async with server:
        await nodo_activa.write_value(ua.Variant(True, ua.VariantType.Boolean))
        while True:
            for var, (nodo, val_medio) in sensores.items():
                await nodo.write_value(ua.Variant(round(val_medio, 2), ua.VariantType.Double))
            await asyncio.sleep(1.5)

async def main():
    print("=== INICIANDO TEST: ESCENARIO NORMAL ===")
    historial = la.crear_historial()

    # Arrancar las 3 zonas simuladas en paralelo
    tareas_zonas = [asyncio.create_task(levantar_zona_normal(n, c)) for n, c in ZONAS.items()]
    await asyncio.sleep(2)

    # Arrancar el cliente del Middleware
    tarea_mw = asyncio.create_task(iniciar_cliente(historial))

    # Esperar 8 segundos para llenar la ventana de lecturas de la media móvil
    await asyncio.sleep(8)

    resultado = la.calcular(historial)
    print("\n--- RESULTADO DEL MIDDLEWARE (ESCENARIO NORMAL) ---")
    for zona in ZONAS:
        print(f"  {zona} -> Estado: {resultado[zona]['Estado_Alarma']} | Mensaje: {resultado[zona]['Mensaje_Alerta']}")
    print(f"  Planta_Global -> Alarma_General: {resultado['Planta_Global']['Alarma_General']} | Zonas_En_Peligro: {resultado['Planta_Global']['Zonas_En_Peligro']}")
    print("---------------------------------------------------")


    # Mantener vivo para que dé tiempo a comprobarlo con Prosys Browser
    await asyncio.sleep(30)
    for t in tareas_zonas + [tarea_mw]:
        t.cancel()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nTest finalizado.")