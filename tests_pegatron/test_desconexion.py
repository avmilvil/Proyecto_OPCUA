import asyncio
import sys
from pathlib import Path

# Añadir la raíz y middleware al path para evitar errores de importación
ROOT_DIR = Path(__file__).resolve().parent.parent
MIDDLEWARE_DIR = ROOT_DIR / "middleware"
sys.path.append(str(ROOT_DIR))
sys.path.append(str(MIDDLEWARE_DIR))

from asyncua import Server, ua
from config import ZONAS
import logica_alarmas as la
from middleware.cliente_zonas import iniciar_cliente

async def levantar_zona(nombre, cfg):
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
        try:
            while True:
                for var, (nodo, val_medio) in sensores.items():
                    await nodo.write_value(ua.Variant(round(val_medio, 2), ua.VariantType.Double))
                await asyncio.sleep(1.5)
        except asyncio.CancelledError:
            await nodo_activa.write_value(ua.Variant(False, ua.VariantType.Boolean))
            print(f"[{nombre}] Servidor apagado -> Zona_Activa = False")

async def main():
    print("=== INICIANDO TEST: DESCONEXIÓN DE ZONA ===")
    historial = la.crear_historial()

    tareas = {n: asyncio.create_task(levantar_zona(n, c)) for n, c in ZONAS.items()}
    await asyncio.sleep(2)
    tarea_mw = asyncio.create_task(iniciar_cliente(historial))

    # Esperar funcionamiento normal inicial
    await asyncio.sleep(6)

    # Apagar Zona 2 de golpe para simular la caída
    print("\n--- APAGANDO ZONA 2 (SIMULANDO CAÍDA DE SERVIDOR) ---")
    tareas["Zona2_Almacen_MSD"].cancel()
    await asyncio.sleep(5)

    res = la.calcular(historial)
    print("\n--- ESTADO TRAS DESCONEXIÓN DE ZONA 2 ---")
    for zona in ZONAS:
        print(f"  {zona} -> Estado: {res[zona]['Estado_Alarma']} | Mensaje: {res[zona]['Mensaje_Alerta']}")
    print(f"  Planta_Global -> Alarma_General: {res['Planta_Global']['Alarma_General']}")
    print("-----------------------------------------------------------------")


    await asyncio.sleep(15)
    for n, t in tareas.items():
        if not t.done():
            t.cancel()
    tarea_mw.cancel()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nTest de desconexión finalizado.")