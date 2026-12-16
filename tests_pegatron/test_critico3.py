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

# Control de estado crítico para las tres zonas
MODO_CRITICO = False

async def levantar_zona_tres_critica(nombre, cfg):
    global MODO_CRITICO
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
                if MODO_CRITICO:
                    if nombre == "Zona1_Soldadura_SMT" and var == "Temperatura_SMT":
                        val = 42.0
                    elif nombre == "Zona2_Almacen_MSD" and var in ["Humedad_Almacen", "Polvo_PM_Media"]:
                        val = 95.0
                    elif nombre == "Zona3_Sala_Testing" and var in ["Temperatura_Testing", "Humedad_Testing"]:
                        val = 48.0
                    else:
                        val = val_medio
                else:
                    val = val_medio
                
                await nodo.write_value(ua.Variant(round(val, 2), ua.VariantType.Double))
            await asyncio.sleep(1.5)

async def main():
    global MODO_CRITICO
    print("=== INICIANDO TEST: TRES ZONAS EN PELIGRO Y RECUPERACIÓN GLOBAL (0 ZONAS) ===")
    historial = la.crear_historial()

    # Arrancar todas las zonas en paralelo
    tareas_zonas = [asyncio.create_task(levantar_zona_tres_critica(n, c)) for n, c in ZONAS.items()]
    await asyncio.sleep(2)
    tarea_mw = asyncio.create_task(iniciar_cliente(historial))

    # Fase 1: Activar modo crítico en las tres zonas simultáneamente
    MODO_CRITICO = True
    print("\n--- FASE 1: ACTIVANDO ANOMALÍAS EN ZONAS 1, 2 Y 3 ---")
    await asyncio.sleep(8)
    
    res_peligro = la.calcular(historial)
    print(f"  Zona1_Soldadura_SMT -> Estado: {res_peligro['Zona1_Soldadura_SMT']['Estado_Alarma']}")
    print(f"  Zona2_Almacen_MSD    -> Estado: {res_peligro['Zona2_Almacen_MSD']['Estado_Alarma']}")
    print(f"  Zona3_Sala_Testing   -> Estado: {res_peligro['Zona3_Sala_Testing']['Estado_Alarma']}")
    print(f"  Planta_Global        -> Alarma_General: {res_peligro['Planta_Global']['Alarma_General']} | Zonas_En_Peligro: {res_peligro['Planta_Global']['Zonas_En_Peligro']}")
    print("-----------------------------------------------------------------")

    await asyncio.sleep(10)

    # Fase 2: Normalizar, REINICIAR EL HISTORIAL y estabilizar
    print("\n--- FASE 2: INYECTANDO VALORES MEDIOS Y REINICIANDO HISTORIAL ---")
    MODO_CRITICO = False
    historial = la.crear_historial()  
    
    for i in range(8):
        await asyncio.sleep(2)
        res_temp = la.calcular(historial)
        print(f"  [Estabilizando {i+1}/8] Z1: {res_temp['Zona1_Soldadura_SMT']['Estado_Alarma']} | Z2: {res_temp['Zona2_Almacen_MSD']['Estado_Alarma']} | Z3: {res_temp['Zona3_Sala_Testing']['Estado_Alarma']} | Zonas en peligro: {res_temp['Planta_Global']['Zonas_En_Peligro']}")

    res_recup = la.calcular(historial)
    print("\n--- RESULTADO FINAL TRAS RECUPERACIÓN GLOBAL ---")
    print(f"  Zona1_Soldadura_SMT -> Estado: {res_recup['Zona1_Soldadura_SMT']['Estado_Alarma']}")
    print(f"  Zona2_Almacen_MSD    -> Estado: {res_recup['Zona2_Almacen_MSD']['Estado_Alarma']}")
    print(f"  Zona3_Sala_Testing   -> Estado: {res_recup['Zona3_Sala_Testing']['Estado_Alarma']}")
    print(f"  Planta_Global        -> Alarma_General: {res_recup['Planta_Global']['Alarma_General']} | Zonas_En_Peligro: {res_recup['Planta_Global']['Zonas_En_Peligro']}")
    print("-----------------------------------------------------------------")

    await asyncio.sleep(5)
    for t in tareas_zonas + [tarea_mw]:
        t.cancel()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nTest de tres zonas finalizado.")