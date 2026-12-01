import asyncio
from servidor_base import iniciar_servidor_zona

CONFIG_ZONA1 = {
    "nombre_servidor": "Servidor_Zona1_SMT",
    "endpoint": "opc.tcp://0.0.0.0:4841/pegatron/zona1/",
    "ruta_xml": "zona1_SMT.xml",
    "namespace_uri": "http://pegatron.com/zona1",
    "nodo_activa": 1102,
    "intervalo_segundos": 2,
    "sensores": {
        "Temperatura_SMT": {"node_id": 1101, "min": 210.0, "max": 260.0},
        "Gases_Flux": {"node_id": 1103, "min": 5.0, "max": 45.0},
    },
}

if __name__ == "__main__":
    try:
        asyncio.run(iniciar_servidor_zona(CONFIG_ZONA1))
    except KeyboardInterrupt:
        pass