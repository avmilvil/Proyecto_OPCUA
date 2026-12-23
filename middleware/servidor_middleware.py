
import asyncio
import sys
from datetime import datetime, timedelta, timezone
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


async def emitir_evento(server, ns_idx, zona_id, sensor_id, alarma_id, evento):
    nodo_sensor = server.get_node(ua.NodeId(sensor_id, ns_idx))
    nodo_alarma = server.get_node(ua.NodeId(alarma_id, ns_idx))
    nodo_zona = server.get_node(ua.NodeId(zona_id, ns_idx))
    nodo_zonas = server.get_node(ua.NodeId(22, ns_idx))
    nodo_planta = server.get_node(ua.NodeId(21, ns_idx))

    # Envío de eventos a la zona y a los nodos superiores
    emisores = [nodo_zona, nodo_zonas, nodo_planta]

    for emisor in emisores:
        evgen = await server.get_event_generator(
            ua.ObjectIds.ExclusiveLimitAlarmType,
            emitting_node=emisor
        )

        e = evgen.event
        e.SourceName = evento["SourceName"]
        e.SourceNode = nodo_sensor.nodeid
        e.NodeId = nodo_alarma.nodeid
        e.ConditionName = evento["ConditionName"]
        e.Message = ua.LocalizedText(evento["Message"])
        e.Severity = evento["Severity"] if evento["ActiveState"] else 100
        e.Retain = evento["ActiveState"]

        setattr(e, "EnabledState/Id", True)
        e.EnabledState = ua.LocalizedText("Enabled")

        setattr(e, "ActiveState/Id", evento["ActiveState"])
        e.ActiveState = ua.LocalizedText(
            "Active" if evento["ActiveState"] else "Inactive"
        )

        estado = evento["LimitState"]
        setattr(e, "LimitState/CurrentState", ua.LocalizedText(estado or "Normal"))
        setattr(e, "LimitState/CurrentState/Id", ua.NodeId(
            getattr(ua.ObjectIds, "ExclusiveLimitStateMachineType_" + estado)
            if estado else 0
        ))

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
        # Activación del histórico de las variables ambientales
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
                    activa = estado_zonas[zona]["conectada"] and estado_zonas[zona]["activa"]

                    nodo_activa = server.get_node(
                        ua.NodeId(cfg["nodo_activa"], ns_idx)
                    )
                    await nodo_activa.write_value(
                        ua.Variant(activa, ua.VariantType.Boolean)
                    )

                    for var, datos in cfg["sensores"].items():
                        media = la.calcular_media(historial[zona][var])
                        evento = la.evaluar_alarma(alarmas, zona, var, media)

                        if evento is not None:
                            await emitir_evento(
                                server, ns_idx, cfg["nodo_zona"],
                                datos["node_id"], datos["alarma_id"], evento
                            )

                            estado = "ACTIVADA" if evento["ActiveState"] else "DESACTIVADA"

                            print(
                                f"[Middleware][ALARMA {estado}] "
                                f"{evento['ConditionName']} -> {evento['Message']}"
                            )

                        nodo_var = nodos_senal[zona][var]

                        # Marca temporal para el registro histórico
                        fecha = datetime.now(timezone.utc)

                        if media is None:
                            await nodo_var.write_value(
                                ua.DataValue(
                                    ua.Variant(0.0, ua.VariantType.Double),
                                    ua.StatusCode(ua.StatusCodes.BadNoCommunication),
                                    SourceTimestamp=fecha,
                                    ServerTimestamp=fecha
                                )
                            )
                        else:
                            media_redondeada = round(float(media), 2)

                            await nodo_var.write_value(
                                ua.DataValue(
                                    ua.Variant(media_redondeada, ua.VariantType.Double),
                                    SourceTimestamp=fecha,
                                    ServerTimestamp=fecha
                                )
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
