import asyncio
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from asyncua import Server, ua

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

    # Carga primero el stub de PA-DIM para evitar exigir DI/IRDI o fechas posteriores a la de asyncua
    await server.import_xml(xmlstring=PADIM_STUB_XML)

    nodos_importados = await server.import_xml(config["ruta_xml"])
    idx = await server.get_namespace_index(config["namespace_uri"])
    print(f"[{config['nombre_servidor']}] XML cargado ({len(nodos_importados)} nodos) | ns={idx}")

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

    async with server:
        print(f"[{config['nombre_servidor']}] Escuchando en {config['endpoint']}")
        await nodo_activa.write_value(ua.Variant(True, ua.VariantType.Boolean))

        # Simulación: episodios anómalos de seis lecturas consecutivas.
        restantes = 0
        sensor_anomalo = None
        try:
            while True:
                if restantes == 0 and random.random() < 0.15:
                    sensor_anomalo = random.choice(list(nodos_sensores))
                    restantes = 6
                    print(f"[SIMULACION] Anomalía en {sensor_anomalo}")
                lecturas = []
                for nombre, info in nodos_sensores.items():
                    valor = round(random.uniform(info["min"], info["max"]), 2)
                    if restantes > 0 and nombre == sensor_anomalo:
                        valor = round(info["max"] + 0.2 * (info["max"] - info["min"]) + random.uniform(0.01, 0.1), 2)
                    await info["nodo"].write_value(ua.Variant(valor, ua.VariantType.Double))
                    lecturas.append(f"{nombre}={valor}")

                print(f"[{config['nombre_servidor']}] Activa=True | " + " | ".join(lecturas))
                restantes = max(0, restantes - 1)
                await asyncio.sleep(intervalo)

        except (asyncio.CancelledError, KeyboardInterrupt):
            print(f"\n[{config['nombre_servidor']}] Deteniendo servidor...")
        finally:
            await nodo_activa.write_value(ua.Variant(False, ua.VariantType.Boolean))
            print(f"[{config['nombre_servidor']}] Zona_Activa = False.")