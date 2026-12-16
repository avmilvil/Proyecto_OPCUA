import asyncio
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from asyncua import Server, ua, uamethod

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


async def iniciar_servidor_zona(config: dict):
    server = Server()
    await server.init()

    server.set_endpoint(config["endpoint"])
    server.set_server_name(config["nombre_servidor"])

    await server.import_xml(xmlstring=PADIM_STUB_XML)
    nodos_importados = await server.import_xml(config["ruta_xml"])
    idx = await server.get_namespace_index(config["namespace_uri"])
    print(f"[{config['nombre_servidor']}] XML cargado ({len(nodos_importados)} nodos) | ns={idx}")

    nodo_zona = server.get_node(f"ns={idx};i={config['nodo_zona']}")
    nodo_activa = server.get_node(f"ns={idx};i={config['nodo_activa']}")
    nodos_sensores = {
        nombre: {
            "nodo": server.get_node(f"ns={idx};i={datos['node_id']}"),
            "min": datos["min"],
            "max": datos["max"],
        }
        for nombre, datos in config["sensores"].items()
    }

    estado_anomalia = {"activa": False}

    @uamethod
    def reiniciar_zona_opcua(parent):
        estado_anomalia["activa"] = False
        print(f"[{config['nombre_servidor']}][MÉTODO OPC UA] Reiniciar_Zona ejecutado -> valores normalizados.")
        return [ua.Variant(f"{config['nombre_servidor']} reiniciada", ua.VariantType.String)]

    @uamethod
    def forzar_anomalia_opcua(parent):
        estado_anomalia["activa"] = True
        print(f"[{config['nombre_servidor']}][MÉTODO OPC UA] Forzar_Anomalia -> ¡ANOMALÍA ACTIVA! Superando umbrales...")
        return [ua.Variant(f"{config['nombre_servidor']} en anomalía", ua.VariantType.String)]

    # Métodos internos entre capas (los invoca el Middleware, no forman parte del companion)
    await nodo_zona.add_method(
        idx, "Reiniciar_Zona", reiniciar_zona_opcua, [], [ua.VariantType.String]
    )
    await nodo_zona.add_method(
        idx, "Forzar_Anomalia", forzar_anomalia_opcua, [], [ua.VariantType.String]
    )

    intervalo = config.get("intervalo_segundos", 2)

    async with server:
        print(f"[{config['nombre_servidor']}] Escuchando en {config['endpoint']}")
        await nodo_activa.write_value(ua.Variant(True, ua.VariantType.Boolean))

        # La anomalía solo empieza cuando el Middleware llama a Forzar_Anomalia
        # (disparo manual o automático espaciado) y dura hasta Reiniciar_Zona.
        try:
            while True:
                lecturas = []
                for nombre, info in nodos_sensores.items():
                    rango = info["max"] - info["min"]
                    if estado_anomalia["activa"]:
                        # Genera valores por encima del umbral máximo para disparar alarma
                        valor = round(info["max"] + random.uniform(rango * 0.15, rango * 0.35), 2)
                    else:
                        # Operación normal dentro del 70% seguro del rango
                        techo_normal = info["min"] + rango * 0.70
                        valor = round(random.uniform(info["min"], techo_normal), 2)

                    await info["nodo"].write_value(ua.Variant(valor, ua.VariantType.Double))
                    lecturas.append(f"{nombre}={valor}")

                tag_estado = "ALARMA" if estado_anomalia["activa"] else "NORMAL"
                print(f"[{config['nombre_servidor']}] ({tag_estado}) | " + " | ".join(lecturas))
                await asyncio.sleep(intervalo)

        except (asyncio.CancelledError, KeyboardInterrupt):
            print(f"\n[{config['nombre_servidor']}] Deteniendo servidor...")
        finally:
            await nodo_activa.write_value(ua.Variant(False, ua.VariantType.Boolean))
            print(f"[{config['nombre_servidor']}] Zona_Activa = False.")