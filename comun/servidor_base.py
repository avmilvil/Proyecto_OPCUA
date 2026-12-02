import asyncio
import random
from asyncua import Server, ua


async def iniciar_servidor_zona(config: dict):
    ## Plantilla base reutilizable para levantar cualquier servidor OPC UA de zona.
    server = Server()
    await server.init()

    # 1. Configuración del endpoint y nombre del servidor
    server.set_endpoint(config["endpoint"])
    server.set_server_name(config["nombre_servidor"])

    # 2. Carga dinámica del XML y obtención del índice de Namespace asignado
    nodos_importados = await server.import_xml(config["ruta_xml"])
    idx = await server.get_namespace_index(config["namespace_uri"])
    print(f"[{config['nombre_servidor']}] XML cargado ({len(nodos_importados)} nodos) | Namespace: ns={idx}")

    # 3. Referencia a los nodos usando los NodeIds de la configuración
    nodo_activa = server.get_node(f"ns={idx};i={config['nodo_activa']}")
    nodos_sensores = {
        nombre: {
            "nodo": server.get_node(f"ns={idx};i={datos['node_id']}"),
            "min": datos["min"],
            "max": datos["max"],
        }
        for nombre, datos in config["sensores"].items()
    }

    intervalo = config.get("intervalo_segundos", 2)

    # 4. Arranque del servidor, bucle de actualización y cierre limpio
    async with server:
        print(f"[{config['nombre_servidor']}] Escuchando en {config['endpoint']}")
        await nodo_activa.write_value(ua.Variant(True, ua.VariantType.Boolean))

        try:
            while True:
                lecturas = []
                for nombre, info in nodos_sensores.items():
                    valor = round(random.uniform(info["min"], info["max"]), 2)
                    await info["nodo"].write_value(ua.Variant(valor, ua.VariantType.Double))
                    lecturas.append(f"{nombre}={valor}")

                print(f"[{config['nombre_servidor']}] Activa=True | " + " | ".join(lecturas))
                await asyncio.sleep(intervalo)

        except (asyncio.CancelledError, KeyboardInterrupt):
            print(f"\n[{config['nombre_servidor']}] Deteniendo servidor...")

        finally:
            # Cierre limpio: marcamos la zona como inactiva antes de apagar
            await nodo_activa.write_value(ua.Variant(False, ua.VariantType.Boolean))
            print(f"[{config['nombre_servidor']}] Zona_Activa = False. Servidor cerrado correctamente.")