import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from asyncua import Client, Server, ua

XML_PATH = (
    Path("xml/planta_pegatron_companion.xml")
    if Path("xml/planta_pegatron_companion.xml").exists()
    else Path("planta_pegatron_companion.xml")
)
ENDPOINT = "opc.tcp://127.0.0.1:4849/pegatron/test"  # puerto propio: no choca con las zonas

# NodeSet2 mínimo de PADIM para validar de forma aislada si no están los XML oficiales en xml/base/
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

# Nodos y umbrales sincronizados con Diccionario_Nodos_OPC_UA_Pegatron-v3
SENALES_ESPERADAS = {
    "Temperatura_SMT": {"id": 111, "unit": "°C", "low": 12.0, "high": 35.0, "alarm_id": 115},
    "Gases_Flux": {"id": 121, "unit": "ppm", "low": 0.0, "high": 1500.0, "alarm_id": 125},
    "Humedad_Almacen": {"id": 211, "unit": "%", "low": 20.0, "high": 60.0, "alarm_id": 215},
    "Polvo_PM": {"id": 221, "unit": "µg/m³", "low": 0.0, "high": 40.0, "alarm_id": 225},
    "Temperatura_Testing": {"id": 311, "unit": "°C", "low": 15.0, "high": 28.0, "alarm_id": 315},
    "Humedad_Testing": {"id": 321, "unit": "%", "low": 30.0, "high": 70.0, "alarm_id": 325},
}

ZONAS_ESPERADAS = {
    "Zona1_Soldadura_SMT": 100,
    "Zona2_Almacen_MSD": 200,
    "Zona3_Sala_Testing": 300,
}


class AlarmEventHandler:
    def __init__(self):
        self.received_events = []

    def event_notification(self, event):
        self.received_events.append(event)


def crear_datavalue_con_timestamp(valor: float) -> ua.DataValue:
    ahora = datetime.now(timezone.utc)
    dv = ua.DataValue(ua.Variant(valor, ua.VariantType.Double))
    dv.SourceTimestamp = ahora
    dv.ServerTimestamp = ahora
    return dv


async def registrar_dependencias_padim(server: Server):
    """
    Carga los NodeSet2 oficiales de DI/IRDI/PADIM si existen en xml/base/,
    o importa el NodeSet2 mínimo de PADIM en memoria para satisfacer RequiredModel.
    """
    base_dir = Path("xml/base")
    archivos_base = [
        base_dir / "Opc.Ua.Di.NodeSet2.xml",
        base_dir / "Opc.Ua.IRDI.NodeSet2.xml",
        base_dir / "Opc.Ua.PADIM.NodeSet2.xml",
    ]
    if all(f.exists() for f in archivos_base):
        for f in archivos_base:
            await server.import_xml(str(f))
        return

    await server.import_xml(xmlstring=PADIM_STUB_XML)


async def run_tests():
    assert XML_PATH.exists(), f"No se encontró el archivo {XML_PATH}"

    server = Server()
    await server.init()
    server.set_endpoint(ENDPOINT)
    server.set_security_policy([ua.SecurityPolicyType.NoSecurity])

    # 1. Importación del XML unificado
    await registrar_dependencias_padim(server)
    imported_nodes = await server.import_xml(str(XML_PATH))
    ns_idx = await server.get_namespace_index("http://pegatron.com/planta")
    assert len(imported_nodes) > 0, "No se importaron nodos desde el XML"
    print(f"[OK] 1. XML '{XML_PATH}' importado correctamente ({len(imported_nodes)} nodos en ns={ns_idx})")

    async with server:
        # Activar persistencia histórica en memoria con el servidor ya iniciado
        for cfg in SENALES_ESPERADAS.values():
            var_node = server.get_node(ua.NodeId(cfg["id"], ns_idx))
            await server.historize_node_data_change(var_node, period=None, count=100)

        async with Client(ENDPOINT) as client:
            # 2. Validar jerarquía de zonas y EventNotifier (SubscribeToEvents=1 + HistoryRead=4 -> 5)
            planta_node = client.get_node(ua.NodeId(21, ns_idx))
            planta_notifier = (await planta_node.read_attribute(ua.AttributeIds.EventNotifier)).Value.Value
            assert planta_notifier == 5, f"Planta_Pegatron EventNotifier esperado=5, actual={planta_notifier}"

            for nombre_zona, zona_id in ZONAS_ESPERADAS.items():
                z_node = client.get_node(ua.NodeId(zona_id, ns_idx))
                type_def = await z_node.read_type_definition()
                assert type_def == ua.NodeId(58, 0), f"{nombre_zona} debe ser BaseObjectType (i=58)"
                notifier = (await z_node.read_attribute(ua.AttributeIds.EventNotifier)).Value.Value
                assert notifier == 5, f"{nombre_zona} EventNotifier esperado=5, actual={notifier}"
            print("[OK] 2. Jerarquía de Planta/Zonas (BaseObjectType) y EventNotifier=5 verificados")

            # 3. Validar las 6 señales PADIM (Double, Scalar, Units, EURange, Historizing, Alarmas)
            for nombre, cfg in SENALES_ESPERADAS.items():
                sig_node = client.get_node(ua.NodeId(cfg["id"], ns_idx))

                # Tipo de dato y rango escalar
                dtype = await sig_node.read_data_type()
                vrank = await sig_node.read_value_rank()
                assert dtype == ua.NodeId(11, 0), f"{nombre}: DataType esperado Double (i=11), actual={dtype}"
                assert vrank == -1, f"{nombre}: ValueRank esperado Scalar (-1), actual={vrank}"

                # Historical Access (Historizing=True y bit HistoryRead activo)
                historizing = (await sig_node.read_attribute(ua.AttributeIds.Historizing)).Value.Value
                access = (await sig_node.read_attribute(ua.AttributeIds.AccessLevel)).Value.Value
                assert historizing is True, f"{nombre}: Historizing debe ser True"
                assert (access & 4) == 4, f"{nombre}: AccessLevel ({access}) no tiene el bit HistoryRead (4)"

                # Unidades de ingeniería
                eu_node = await sig_node.get_child("0:EngineeringUnits")
                eu_val = await eu_node.read_value()
                assert eu_val.DisplayName.Text == cfg["unit"], f"{nombre}: unidad esperada {cfg['unit']}"

                # Objeto de alarma ExclusiveLimitAlarmType y límites
                alarm_node = client.get_node(ua.NodeId(cfg["alarm_id"], ns_idx))
                alarm_type = await alarm_node.read_type_definition()
                assert alarm_type == ua.NodeId(9341, 0), f"{nombre}: alarma debe ser ExclusiveLimitAlarmType (i=9341)"

                high_val = await (await alarm_node.get_child("0:HighLimit")).read_value()
                low_val = await (await alarm_node.get_child("0:LowLimit")).read_value()
                assert high_val == cfg["high"] and low_val == cfg["low"], (
                    f"{nombre}: límites esperados ({cfg['low']}, {cfg['high']}), actuales ({low_val}, {high_val})"
                )

            print("[OK] 3. Las 6 señales analógicas, unidades, atributos históricos y límites de alarma son válidos")

            # 4. Prueba funcional de Historical Access (escritura con timestamp + consulta de histórico)
            srv_temp_node = server.get_node(ua.NodeId(111, ns_idx))
            cli_temp_node = client.get_node(ua.NodeId(111, ns_idx))

            t_inicio = datetime.now(timezone.utc) - timedelta(seconds=2)
            await srv_temp_node.write_value(crear_datavalue_con_timestamp(25.0))
            await asyncio.sleep(0.15)
            await srv_temp_node.write_value(crear_datavalue_con_timestamp(38.5))
            await asyncio.sleep(0.15)
            t_fin = datetime.now(timezone.utc) + timedelta(seconds=2)

            historial = await cli_temp_node.read_raw_history(starttime=t_inicio, endtime=t_fin, numvalues=100)
            valores_hist = [dv.Value.Value for dv in historial]
            assert 25.0 in valores_hist and 38.5 in valores_hist, f"Histórico incompleto: {valores_hist}"
            print(f"[OK] 4. Historical Access operativo (valores recuperados: {valores_hist})")

            # 5. Prueba funcional de Alarma como Evento (OPC UA Part 9)
            handler = AlarmEventHandler()
            sub = await client.create_subscription(100, handler)
            cli_zona1 = client.get_node(ua.NodeId(100, ns_idx))
            await sub.subscribe_events(cli_zona1, ua.ObjectIds.ExclusiveLimitAlarmType)

            srv_zona1 = server.get_node(ua.NodeId(100, ns_idx))
            evgen = await server.get_event_generator(
                ua.ObjectIds.ExclusiveLimitAlarmType,
                emitting_node=srv_zona1,
            )
            evgen.event.SourceName = "Temperatura_SMT"
            evgen.event.SourceNode = srv_temp_node.nodeid
            evgen.event.Message = ua.LocalizedText("ALARMA ALTA: Temperatura_SMT = 38.5 °C (Límite: 35.0 °C)")
            evgen.event.Severity = 800
            evgen.event.ConditionName = "Alarma_Temperatura_SMT"
            evgen.event.HighLimit = 35.0
            evgen.event.LowLimit = 12.0
            await evgen.trigger()

            await asyncio.sleep(0.3)
            assert len(handler.received_events) >= 1, "El cliente no recibió el evento de alarma"
            evento = handler.received_events[0]
            print(f"[OK] 5. Evento de alarma recibido correctamente -> '{evento.Message.Text}' (Severidad: {evento.Severity})")

            await sub.delete()

            # 6. Métodos y variables de estado del HMI (Reiniciar_Sistema, Parar_Alarma, trigger)
            nodos_hmi = {
                23: ("Reiniciar_Sistema", ua.NodeClass.Method),
                25: ("Alarma_General", ua.NodeClass.Variable),
                26: ("Zonas_En_Peligro", ua.NodeClass.Variable),
                27: ("Disparar_Alarma_Aleatoria", ua.NodeClass.Method),
            }
            for zona_id in ZONAS_ESPERADAS.values():
                nodos_hmi[zona_id + 3] = ("Estado_Alarma", ua.NodeClass.Variable)
                nodos_hmi[zona_id + 4] = ("Parar_Alarma", ua.NodeClass.Method)

            for node_id, (nombre, clase) in nodos_hmi.items():
                nodo = client.get_node(ua.NodeId(node_id, ns_idx))
                browse = await nodo.read_browse_name()
                node_class = await nodo.read_node_class()
                assert browse.Name == nombre, f"ns={ns_idx};i={node_id}: esperado {nombre}, actual {browse.Name}"
                assert node_class == clase, f"{nombre} (i={node_id}): NodeClass {node_class}"
                if clase == ua.NodeClass.Method:
                    salida = await (await nodo.get_child("0:OutputArguments")).read_value()
                    assert salida[0].DataType == ua.NodeId(12, 0), f"{nombre}: la salida debe ser String"
            print(f"[OK] 6. {len(nodos_hmi)} nodos del HMI (métodos con OutputArguments y variables de estado) válidos")

    print("\nTODAS LAS VALIDACIONES DE LA OPCIÓN 1 PASARON CORRECTAMENTE.")


if __name__ == "__main__":
    asyncio.run(run_tests())