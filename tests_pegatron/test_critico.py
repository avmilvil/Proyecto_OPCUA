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

TEMP_ACTUAL = 42.0  # Valor crítico (> 35.0 °C) para disparar alarma

async def levantar_zona_critica(nombre, cfg):
    global TEMP_ACTUAL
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
                val = TEMP_ACTUAL if var == "Temperatura_SMT" else val_medio
                await nodo.write_value(ua.Variant(round(val, 2), ua.VariantType.Double))
            await asyncio.sleep(1.5)

async def main():
    global TEMP_ACTUAL
    print("=== INICIANDO TEST: ESCENARIO CRÍTICO Y RECUPERACIÓN ===")
    historial = la.crear_historial()

    # Arrancar zonas en paralelo
    tareas_zonas = [asyncio.create_task(levantar_zona_critica(n, c)) for n, c in ZONAS.items()]
    await asyncio.sleep(2)
    tarea_mw = asyncio.create_task(iniciar_cliente(historial))

    # Esperar a que la media móvil suba y detecte PELIGRO
    await asyncio.sleep(8)
    res_peligro = la.calcular(historial)
    print("\n--- FASE 1: ALERTA ACTIVADA (PELIGRO) ---")
    print(f"  Zona1_Soldadura_SMT -> Estado: {res_peligro['Zona1_Soldadura_SMT']['Estado_Alarma']} | Mensaje: {res_peligro['Zona1_Soldadura_SMT']['Mensaje_Alerta']}")
    print(f"  Planta_Global -> Alarma_General: {res_peligro['Planta_Global']['Alarma_General']} | Zonas_En_Peligro: {res_peligro['Planta_Global']['Zonas_En_Peligro']}")
    print("-----------------------------------------------------------------")

    await asyncio.sleep(15)

    # Normalizar temperatura a 24.0 °C para comprobar la recuperación
    print("--- FASE 2: INYECTANDO VALORES NORMALES (24.0 °C) PARA RECUPERACIÓN ---")
    TEMP_ACTUAL = 24.0
    await asyncio.sleep(9)

    res_recup = la.calcular(historial)
    print(f"  Zona1_Soldadura_SMT -> Estado: {res_recup['Zona1_Soldadura_SMT']['Estado_Alarma']} | Mensaje: {res_recup['Zona1_Soldadura_SMT']['Mensaje_Alerta']}")
    print(f"  Planta_Global -> Alarma_General: {res_recup['Planta_Global']['Alarma_General']} | Zonas_En_Peligro: {res_recup['Planta_Global']['Zonas_En_Peligro']}")
    print("-----------------------------------------------------------------")
   

    await asyncio.sleep(20)
    for t in tareas_zonas + [tarea_mw]:
        t.cancel()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nTest crítico finalizado.")
