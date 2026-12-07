import asyncio
import random
from asyncua import Server, ua


async def _obtener_o_crear_variable(server: Server, idx: int, node_id_num: int, nombre: str, valor_inicial):
    node_id = ua.NodeId(node_id_num, idx)
    nodo = server.get_node(node_id)
    try:
        await nodo.read_value()
        return nodo
    except Exception:
        pass

    # Si no existe aún en el AddressSpace, lo creamos bajo Objects con el NodeId numérico esperado
    return await server.nodes.objects.add_variable(node_id, f"{idx}:{nombre}", valor_inicial)


async def iniciar_servidor_zona(config: dict):
    """Plantilla base reutilizable para levantar cualquier servidor OPC UA de zona."""
    server = Server()
    await server.init()

    # 1. Configuración del endpoint y nombre del servidor
    server.set_endpoint(config["endpoint"])
    server.set_server_name(config["nombre_servidor"])

    # 2. Registrar namespace de planta y preparar nodos de zona/sensores
    idx = await server.register_namespace(config["namespace_uri"])
    print(f"[{config['nombre_servidor']}] Namespace listo: {config['namespace_uri']} (ns={idx})")

    nodo_activa = await _obtener_o_crear_variable(
        server,
        idx,
        config["nodo_activa"],
        "Zona_Activa",
        ua.Variant(True, ua.VariantType.Boolean),
    )

    nodos_sensores = {}
    for nombre, datos in config["sensores"].items():
        nodo_sensor = await _obtener_o_crear_variable(
            server,
            idx,
            datos["node_id"],
            nombre,
            ua.Variant(0.0, ua.VariantType.Double),
        )
        nodos_sensores[nombre] = {
            "nodo": nodo_sensor,
            "min": datos["min"],
            "max": datos["max"],
        }

    intervalo = config.get("intervalo_segundos", 2)

    # 3. Arranque del servidor, bucle de actualización y cierre limpio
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
            await nodo_activa.write_value(ua.Variant(False, ua.VariantType.Boolean))
            print(f"[{config['nombre_servidor']}] Zona_Activa = False. Servidor cerrado correctamente.")