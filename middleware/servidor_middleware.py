import asyncio
import sys
from datetime import timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
MW_DIR = Path(__file__).resolve().parent
sys.path.extend([str(ROOT_DIR), str(MW_DIR)])

from asyncua import Server, ua
from config import MIDDLEWARE, ZONAS
import logica_alarmas as la
from cliente_zonas import crear_estado_zonas, iniciar_cliente

PADIM_STUB_XML = """<?xml version="1.0" encoding="utf-8"?>
<UANodeSet xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
           xmlns:xsd="http://www.w3.org/2001/XMLSchema"
           xmlns:uax="http://opcfoundation.org/UA/2008/02/Types.xsd"
           xmlns="http://opcfoundation.org/UA/2011/03/UANodeSet.xsd">
  <NamespaceUris>
    <Uri>http://opcfoundation.org/UA/PADIM/</Uri>
  </NamespaceUris>
  <Models>
    <Model ModelUri="http://opcfoundation.org/UA/PADIM/" Version="1.02.0" PublicationDate="2025-11-10T00:00:00Z">
      <RequiredModel ModelUri="http://opcfoundation.org/UA/" Version="1.05.03" PublicationDate="2023-12-15T00:00:00Z" />
    </Model>
  </Models>
  <UAObjectType NodeId="ns=1;i=1021" BrowseName="1:SignalSetType">
    <DisplayName>SignalSetType</DisplayName>
    <References>
      <Reference ReferenceType="i=45" IsForward="false">i=58</Reference>
    </References>
  </UAObjectType>
  <UAObjectType NodeId="ns=1;i=1022" BrowseName="1:AnalogSignalType">
    <DisplayName>AnalogSignalType</DisplayName>
    <References>
      <Reference ReferenceType="i=45" IsForward="false">i=58</Reference>
    </References>
  </UAObjectType>
  <UAVariableType NodeId="ns=1;i=1111" BrowseName="1:AnalogSignalVariableType" DataType="i=26">
    <DisplayName>AnalogSignalVariableType</DisplayName>
    <References>
      <Reference ReferenceType="i=45" IsForward="false">i=63</Reference>
    </References>
  </UAVariableType>
</UANodeSet>
"""


async def emitir_evento(server: Server, ns_idx: int, zona_id: int, sensor_id: int, evento: dict):
    nodo_zona = server.get_node(ua.NodeId(zona_id, ns_idx))
    nodo_sensor = server.get_node(ua.NodeId(sensor_id, ns_idx))

    evgen = await server.get_event_generator(
        ua.ObjectIds.ExclusiveLimitAlarmType,
        emitting_node=nodo_zona,
    )
    evgen.event.SourceName = evento["SourceName"]
    evgen.event.SourceNode = nodo_sensor.nodeid
    evgen.event.Message = ua.LocalizedText(evento["Message"])
    evgen.event.Severity = evento["Severity"]
    await evgen.trigger()


async def main():
    historial = la.crear_historial()
    alarmas = la.crear_alarmas()
    estado_zonas = crear_estado_zonas()

    server = Server()
    await server.init()
    server.set_endpoint(MIDDLEWARE["endpoint"])
    server.set_server_name(MIDDLEWARE["nombre_servidor"])

    await server.import_xml(xmlstring=PADIM_STUB_XML)
    nodos_xml = await server.import_xml(MIDDLEWARE["ruta_xml"])
    ns_idx = await server.get_namespace_index(MIDDLEWARE["namespace_uri"])
    print(f"[Middleware] XML cargado ({len(nodos_xml)} nodos) | ns={ns_idx}")

    nodos_senal = {
        zona: {
            var: server.get_node(ua.NodeId(datos["node_id"], ns_idx))
            for var, datos in cfg["sensores"].items()
        }
        for zona, cfg in ZONAS.items()
    }

    async with server:
        for zona_vars in nodos_senal.values():
            for nodo_var in zona_vars.values():
                await server.historize_node_data_change(
                    nodo_var, period=timedelta(hours=1), count=500
                )

        print(f"[Middleware] Escuchando en {MIDDLEWARE['endpoint']} (Historico activo)")
        tarea_cliente = asyncio.create_task(
            iniciar_cliente(historial, estado_zonas, alarmas)
        )

        try:
            while True:
                for zona, cfg in ZONAS.items():
                    for var, datos in cfg["sensores"].items():
                        media = la.calcular_media(historial[zona][var])
                        evento = la.evaluar_alarma(alarmas, zona, var, media)
                        if evento is not None:
                            await emitir_evento(
                                server, ns_idx, cfg["nodo_zona"], datos["node_id"], evento
                            )
                            print(f"[Middleware][EVENTO] {evento['ConditionName']} -> {evento['Message']}")

                        nodo_var = nodos_senal[zona][var]
                        if media is None:
                            await nodo_var.write_value(
                                ua.DataValue(
                                    ua.Variant(0.0, ua.VariantType.Double),
                                    ua.StatusCode(ua.StatusCodes.BadNoCommunication),
                                )
                            )
                        else:
                            media_redondeada = round(float(media), 2)
                            await nodo_var.write_value(
                                ua.Variant(media_redondeada, ua.VariantType.Double)
                            )

                resumen = la.calcular(historial, alarmas)
                glob = resumen["Planta_Global"]
                print(
                    f"[Middleware] Alarma_General={glob['Alarma_General']} | "
                    f"Zonas_En_Peligro={glob['Zonas_En_Peligro']}"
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