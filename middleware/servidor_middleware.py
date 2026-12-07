
import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))

from asyncua import Server, ua
import logica_alarmas as la
from cliente_zonas import iniciar_cliente, crear_estado_zonas


async def main():
    historial = la.crear_historial()
    estado_zonas = crear_estado_zonas()

    server = Server()
    await server.init()
    server.set_endpoint("opc.tcp://0.0.0.0:4840/")
    server.set_server_name("Middleware_Planta_Pegatron")

    idx = await server.register_namespace("http://pegatron.com/planta")
    # Crear la jerarquía principal de nodos
    planta = await server.nodes.objects.add_object(idx, "Planta_Pegatron")
    
    obj_global = await planta.add_object(idx, "Planta_Global")
    nodos_global = {
        "Alarma_General": await obj_global.add_variable(
            idx, "Alarma_General", ua.Variant(False, ua.VariantType.Boolean)
        ),
        "Zonas_En_Peligro": await obj_global.add_variable(
            idx, "Zonas_En_Peligro", ua.Variant(0, ua.VariantType.Int32)
        ),
    }

    # nodos de alarmas y medias para cada zona
    nodos_zonas = {}
    nodos_estado_zonas = {}

    for zona, variables in la.UMBRALES.items():
        obj_zona = await planta.add_object(idx, zona)

        nodos_zonas[zona] = {}

        for var in variables:
            nombre_media = f"{var}_Media"

            nodos_zonas[zona][nombre_media] = await obj_zona.add_variable(
                idx,
                nombre_media,
                ua.Variant(0.0, ua.VariantType.Double)
            )

        nodos_zonas[zona]["Estado_Alarma"] = await obj_zona.add_variable(
            idx,
            "Estado_Alarma",
            ua.Variant("SIN_DATOS", ua.VariantType.String)
        )

        nodos_zonas[zona]["Mensaje_Alerta"] = await obj_zona.add_variable(
            idx,
            "Mensaje_Alerta",
            ua.Variant("Sin lecturas válidas", ua.VariantType.String)
        )

        # nodos de conexion y disponibilidad de cada zona
        nodos_estado_zonas[zona] = {
            "Conectada": await obj_zona.add_variable(idx,"Conectada",ua.Variant(False, ua.VariantType.Boolean)
            ),
            "Activa": await obj_zona.add_variable(idx,"Activa",ua.Variant(False, ua.VariantType.Boolean)
            ),
            "Estado_Conexion": await obj_zona.add_variable(idx,"Estado_Conexion",ua.Variant("DESCONECTADA", ua.VariantType.String)
            ),
            "Error_Conexion": await obj_zona.add_variable(idx,"Error_Conexion",ua.Variant("", ua.VariantType.String)
            ),
            "Ultima_Actualizacion": await obj_zona.add_variable(idx, "Ultima_Actualizacion",ua.Variant("", ua.VariantType.String)
            ),
        }

    async with server:
        print(
            f"[Middleware] Servidor Planta_Pegatron escuchando "
            f"en opc.tcp://0.0.0.0:4840/ (ns={idx})"
        )

        tarea_cliente = asyncio.create_task(
            iniciar_cliente(historial, estado_zonas)
        )

        try:
            while True:
                resultado = la.calcular(historial)
                glob = resultado["Planta_Global"]

                await nodos_global["Alarma_General"].write_value(
                    ua.Variant(
                        glob["Alarma_General"],
                        ua.VariantType.Boolean
                    )
                )

                await nodos_global["Zonas_En_Peligro"].write_value(
                    ua.Variant(
                        glob["Zonas_En_Peligro"],
                        ua.VariantType.Int32
                    )
                )

                # Publicar resultados de alarmas y medias por zona
                for zona, datos in nodos_zonas.items():
                    res_zona = resultado[zona]

                    for clave, nodo in datos.items():
                        valor = res_zona[clave]

                        if clave.endswith("_Media"):
                            val_num = round(valor, 2) if valor is not None else 0.0

                            await nodo.write_value(
                                ua.Variant(val_num, ua.VariantType.Double)
                            )
                        else:
                            await nodo.write_value(
                                ua.Variant(str(valor), ua.VariantType.String)
                            )

                # Publicar estado de conexion y disponibilidad
                for zona, nodos in nodos_estado_zonas.items():
                    estado = estado_zonas[zona]

                    conectada = estado["conectada"]
                    activa = estado["activa"]

                    if not conectada:
                        estado_conexion = "DESCONECTADA"
                    elif activa is True:
                        estado_conexion = "CONECTADA_ACTIVA"
                    elif activa is False:
                        estado_conexion = "CONECTADA_INACTIVA"
                    else:
                        estado_conexion = "ESTADO_DESCONOCIDO"

                    await nodos["Conectada"].write_value(
                        ua.Variant(bool(conectada), ua.VariantType.Boolean)
                    )

                    await nodos["Activa"].write_value(
                        ua.Variant(activa is True, ua.VariantType.Boolean)
                    )

                    await nodos["Estado_Conexion"].write_value(
                        ua.Variant(estado_conexion, ua.VariantType.String)
                    )

                    await nodos["Error_Conexion"].write_value(
                        ua.Variant(estado["error"] or "", ua.VariantType.String)
                    )

                    await nodos["Ultima_Actualizacion"].write_value(
                        ua.Variant(
                            estado["ultima_actualizacion"] or "",
                            ua.VariantType.String
                        )
                    )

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
