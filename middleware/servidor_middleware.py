import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from asyncua import Server, ua
import logica_alarmas as la
from cliente_zonas import iniciar_cliente

async def main():
    # 1. Crear el historial compartido entre Marley (cliente) y Emin (lógica)
    historial = la.crear_historial()

    # 2. Inicializar el servidor OPC UA del Middleware (puerto 4840)
    server = Server()
    await server.init()
    server.set_endpoint("opc.tcp://0.0.0.0:4840/")
    server.set_server_name("Middleware_Planta_Pegatron")

    idx = await server.register_namespace("http://pegatron.com/planta")

    # 3. Crear la jerarquía de nodos bajo Objects/Planta_Pegatron
    planta = await server.nodes.objects.add_object(idx, "Planta_Pegatron")

    # Nodos globales
    obj_global = await planta.add_object(idx, "Planta_Global")
    nodos_global = {
        "Alarma_General": await obj_global.add_variable(
            idx, "Alarma_General", ua.Variant(True, ua.VariantType.Boolean)
        ),
        "Zonas_En_Peligro": await obj_global.add_variable(
            idx, "Zonas_En_Peligro", ua.Variant(0, ua.VariantType.Int32)
        ),
    }

    # Nodos por cada zona (generados dinámicamente desde UMBRALES)
    nodos_zonas = {}
    for zona, variables in la.UMBRALES.items():
        obj_zona = await planta.add_object(idx, zona)
        nodos_zonas[zona] = {}

        for var in variables:
            nombre_media = f"{var}_Media"
            nodos_zonas[zona][nombre_media] = await obj_zona.add_variable(
                idx, nombre_media, ua.Variant(0.0, ua.VariantType.Double)
            )

        nodos_zonas[zona]["Estado_Alarma"] = await obj_zona.add_variable(
            idx, "Estado_Alarma", ua.Variant(False, ua.VariantType.Boolean)
        )
        nodos_zonas[zona]["Mensaje_Alerta"] = await obj_zona.add_variable(
            idx, "Mensaje_Alerta", ua.Variant("Sin lecturas válidas", ua.VariantType.String)
        )

    # 4. Arrancar servidor + cliente de zonas en paralelo
    async with server:
        print(f"[Middleware] Servidor Planta_Pegatron escuchando en opc.tcp://0.0.0.0:4840/ (ns={idx})")
        tarea_cliente = asyncio.create_task(iniciar_cliente(historial))

        try:
            while True:
                resultado = la.calcular(historial)

                # Publicar datos globales
                glob = resultado["Planta_Global"]
                await nodos_global["Alarma_General"].write_value(
                    ua.Variant(not glob["Alarma_General"], ua.VariantType.Boolean)
                )
                await nodos_global["Zonas_En_Peligro"].write_value(
                    ua.Variant(glob["Zonas_En_Peligro"], ua.VariantType.Int32)
                )

                # Publicar datos de cada zona
                for zona, datos in nodos_zonas.items():
                    res_zona = resultado[zona]
                    for clave, nodo in datos.items():
                        valor = res_zona[clave]
                        if clave.endswith("_Media"):
                            # Si aún no hay datos (None), publicamos 0.0 para evitar error de tipo Double
                            val_num = round(valor, 2) if valor is not None else 0.0
                            await nodo.write_value(ua.Variant(val_num, ua.VariantType.Double))
                        elif clave == "Estado_Alarma":
                            estado_txt = str(valor).upper()
                            if estado_txt == "SIN_DATOS":
                                await nodo.write_value(
                                    ua.DataValue(
                                        ua.Variant(False, ua.VariantType.Boolean),
                                        ua.StatusCode(ua.StatusCodes.BadNoCommunication),
                                    )
                                )
                            else:
                                es_normal = estado_txt == "NORMAL"
                                await nodo.write_value(ua.Variant(es_normal, ua.VariantType.Boolean))
                        else:
                            await nodo.write_value(ua.Variant(str(valor), ua.VariantType.String))
                await asyncio.sleep(2)

        except (asyncio.CancelledError, KeyboardInterrupt):
            print("\n[Middleware] Deteniendo servidor y cliente...")
        finally:
            tarea_cliente.cancel()
            await asyncio.gather(tarea_cliente, return_exceptions=True)
            print("[Middleware] Cerrado correctamente.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass