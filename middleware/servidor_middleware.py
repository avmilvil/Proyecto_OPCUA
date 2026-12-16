import asyncio
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
MW_DIR = Path(__file__).resolve().parent
sys.path.extend([str(ROOT_DIR), str(MW_DIR)])

from asyncua import Client, Server, ua, uamethod
from config import (
    ALARMA_GENERAL_ID,
    DISPARAR_ALARMA_ALEATORIA_ID,
    INTERVALO_ALARMA_AUTO,
    MIDDLEWARE,
    REINICIAR_SISTEMA_ID,
    ZONAS,
    ZONAS_EN_PELIGRO_ID,
)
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


async def emitir_evento(
    server: Server,
    ns_idx: int,
    zona_id: int,
    sensor_id: int,
    source_name: str,
    mensaje: str,
    severidad: int,
):
    nodo_zona = server.get_node(ua.NodeId(zona_id, ns_idx))
    nodo_sensor = server.get_node(ua.NodeId(sensor_id, ns_idx))

    evgen = await server.get_event_generator(
        ua.ObjectIds.ExclusiveLimitAlarmType,
        emitting_node=nodo_zona,
    )
    evgen.event.SourceName = source_name
    evgen.event.SourceNode = nodo_sensor.nodeid
    evgen.event.Message = ua.LocalizedText(mensaje)
    evgen.event.Severity = severidad
    await evgen.trigger()


async def llamar_metodo_zona(nombre_zona: str, metodo: str) -> bool:
    """Llama a un método interno (Reiniciar_Zona / Forzar_Anomalia) del servidor de zona."""
    cfg = ZONAS[nombre_zona]
    endpoint_local = cfg["endpoint"].replace("0.0.0.0", "127.0.0.1")
    try:
        async with Client(url=endpoint_local) as client:
            idx = await client.get_namespace_index(cfg["namespace_uri"])
            nodo_zona = client.get_node(ua.NodeId(cfg["nodo_zona"], idx))
            await nodo_zona.call_method(f"{idx}:{metodo}")
        return True
    except Exception as exc:
        print(f"[Middleware] Aviso al llamar {metodo} en {nombre_zona}: {exc}")
        return False


async def main():
    historial = la.crear_historial()
    alarmas = la.crear_alarmas()
    reconocidas = la.crear_reconocidas()
    zonas_forzadas = set()  # zonas a las que ya se les ha forzado una anomalía
    estado_zonas = crear_estado_zonas()

    server = Server()
    await server.init()
    server.set_endpoint(MIDDLEWARE["endpoint"])
    server.set_server_name(MIDDLEWARE["nombre_servidor"])

    await server.import_xml(xmlstring=PADIM_STUB_XML)
    nodos_xml = await server.import_xml(MIDDLEWARE["ruta_xml"])
    ns_idx = await server.get_namespace_index(MIDDLEWARE["namespace_uri"])
    print(f"[Middleware] XML cargado ({len(nodos_xml)} nodos) | ns={ns_idx}")

    async def limpiar_y_reiniciar_zona(nombre_zona: str):
        cfg = ZONAS[nombre_zona]
        await llamar_metodo_zona(nombre_zona, "Reiniciar_Zona")
        reconocidas[nombre_zona] = False
        zonas_forzadas.discard(nombre_zona)
        estaba_en_alarma = la.zona_en_alarma(alarmas, nombre_zona)
        for var in cfg["sensores"]:
            alarmas[nombre_zona][var] = None
            historial[nombre_zona][var].clear()
        if estaba_en_alarma:
            primer_sensor = next(iter(cfg["sensores"].values()))
            await emitir_evento(
                server,
                ns_idx,
                cfg["nodo_zona"],
                primer_sensor["node_id"],
                nombre_zona,
                f"{nombre_zona} normalizada",
                100,
            )

    async def disparar_alarma_aleatoria() -> str:
        candidatas = [
            zona
            for zona, est in estado_zonas.items()
            if est["conectada"]
            and est["activa"]
            and zona not in zonas_forzadas
            and not la.zona_en_alarma(alarmas, zona)
        ]
        if not candidatas:
            return "Ninguna zona disponible para disparar una alarma"
        zona = random.choice(candidatas)
        if not await llamar_metodo_zona(zona, "Forzar_Anomalia"):
            return f"No se pudo forzar la anomalía en {zona}"
        zonas_forzadas.add(zona)
        print(f"[Middleware][TRIGGER] Anomalía forzada en {zona}")
        return zona

    # Método 1 (global) — Reiniciar_Sistema (companion ns=1;i=23)
    @uamethod
    async def reiniciar_sistema_opcua(parent):
        for zona in ZONAS:
            await limpiar_y_reiniciar_zona(zona)
        print("[Middleware][MÉTODO OPC UA] Reiniciar_Sistema ejecutado: planta normalizada.")
        return [ua.Variant("Sistema reiniciado: zonas normalizadas y alarmas limpiadas", ua.VariantType.String)]

    server.link_method(server.get_node(ua.NodeId(REINICIAR_SISTEMA_ID, ns_idx)), reiniciar_sistema_opcua)

    # Método 2 (por zona) — Parar_Alarma (companion ns=1;i=N04): reconoce la alarma
    def crear_parar_alarma(nombre_zona: str):
        @uamethod
        async def parar_alarma_opcua(parent):
            cfg = ZONAS[nombre_zona]
            if not la.zona_en_alarma(alarmas, nombre_zona):
                return [ua.Variant(f"{nombre_zona} no tiene alarmas activas", ua.VariantType.String)]
            reconocidas[nombre_zona] = True
            primer_sensor = next(iter(cfg["sensores"].values()))
            await emitir_evento(
                server,
                ns_idx,
                cfg["nodo_zona"],
                primer_sensor["node_id"],
                nombre_zona,
                f"{nombre_zona}: alarma reconocida",
                100,
            )
            print(f"[Middleware][MÉTODO OPC UA] Parar_Alarma ejecutado en {nombre_zona}.")
            return [ua.Variant(f"Alarma de {nombre_zona} reconocida", ua.VariantType.String)]

        return parar_alarma_opcua

    for nombre_zona, cfg in ZONAS.items():
        server.link_method(
            server.get_node(ua.NodeId(cfg["nodo_parar_alarma"], ns_idx)),
            crear_parar_alarma(nombre_zona),
        )

    # Trigger — Disparar_Alarma_Aleatoria (companion ns=1;i=27)
    @uamethod
    async def disparar_alarma_opcua(parent):
        return [ua.Variant(await disparar_alarma_aleatoria(), ua.VariantType.String)]

    server.link_method(
        server.get_node(ua.NodeId(DISPARAR_ALARMA_ALEATORIA_ID, ns_idx)), disparar_alarma_opcua
    )

    async def disparo_automatico():
        if INTERVALO_ALARMA_AUTO is None:
            return
        while True:
            await asyncio.sleep(random.uniform(*INTERVALO_ALARMA_AUTO))
            resultado = await disparar_alarma_aleatoria()
            print(f"[Middleware][TRIGGER AUTO] {resultado}")

    nodo_alarma_general = server.get_node(ua.NodeId(ALARMA_GENERAL_ID, ns_idx))
    nodo_zonas_peligro = server.get_node(ua.NodeId(ZONAS_EN_PELIGRO_ID, ns_idx))
    nodos_estado = {
        zona: server.get_node(ua.NodeId(cfg["nodo_estado"], ns_idx)) for zona, cfg in ZONAS.items()
    }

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

        print(f"[Middleware] Escuchando en {MIDDLEWARE['endpoint']} (Histórico activo)")
        # evaluar=False: el cliente solo registra lecturas; las alarmas se evalúan
        # aquí para que cada cambio de estado genere su evento OPC UA.
        tarea_cliente = asyncio.create_task(
            iniciar_cliente(historial, estado_zonas, alarmas, evaluar=False)
        )
        tarea_trigger = asyncio.create_task(disparo_automatico())

        try:
            while True:
                ahora = datetime.now(timezone.utc)
                for zona, cfg in ZONAS.items():
                    if not estado_zonas[zona]["conectada"]:
                        # Un servidor de zona que se reinicia arranca sin anomalía
                        zonas_forzadas.discard(zona)
                    for var, datos in cfg["sensores"].items():
                        media = la.calcular_media(historial[zona][var])
                        evento = la.evaluar_alarma(alarmas, zona, var, media)
                        if evento is not None:
                            if evento["ActiveState"]:
                                # Nueva alarma: hay que volver a reconocerla
                                reconocidas[zona] = False
                            await emitir_evento(
                                server,
                                ns_idx,
                                cfg["nodo_zona"],
                                datos["node_id"],
                                evento["SourceName"],
                                evento["Message"],
                                evento["Severity"],
                            )
                            print(f"[Middleware][EVENTO] {evento['ConditionName']} -> {evento['Message']}")

                        nodo_var = nodos_senal[zona][var]
                        if media is None:
                            dv = ua.DataValue(
                                Value=ua.Variant(0.0, ua.VariantType.Double),
                                StatusCode=ua.StatusCode(ua.StatusCodes.BadNoCommunication),
                                SourceTimestamp=ahora,
                                ServerTimestamp=ahora,
                            )
                        else:
                            media_redondeada = round(float(media), 2)
                            dv = ua.DataValue(
                                Value=ua.Variant(media_redondeada, ua.VariantType.Double),
                                SourceTimestamp=ahora,
                                ServerTimestamp=ahora,
                            )
                        await nodo_var.write_value(dv)

                    if not la.zona_en_alarma(alarmas, zona):
                        reconocidas[zona] = False
                    estado = la.estado_zona(
                        alarmas, reconocidas, zona, estado_zonas[zona]["conectada"]
                    )
                    await nodos_estado[zona].write_value(ua.Variant(estado, ua.VariantType.String))

                resumen = la.calcular(historial, alarmas)
                glob = resumen["Planta_Global"]
                await nodo_alarma_general.write_value(
                    ua.Variant(glob["Alarma_General"], ua.VariantType.Boolean)
                )
                await nodo_zonas_peligro.write_value(
                    ua.Variant(glob["Zonas_En_Peligro"], ua.VariantType.Int32)
                )
                print(
                    f"[Middleware] Alarma_General={glob['Alarma_General']} | "
                    f"Zonas_En_Peligro={glob['Zonas_En_Peligro']}"
                )
                await asyncio.sleep(2)

        except (asyncio.CancelledError, KeyboardInterrupt):
            print("\n[Middleware] Deteniendo servidor y cliente...")
        finally:
            tarea_cliente.cancel()
            tarea_trigger.cancel()
            await asyncio.gather(tarea_cliente, tarea_trigger, return_exceptions=True)
            print("[Middleware] Cerrado correctamente.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass