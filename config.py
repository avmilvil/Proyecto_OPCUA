from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INTERVALO_SEGUNDOS = 2

# XML unificado con Companion Specification
RUTA_XML_PLANTA = str(BASE_DIR / "xml" / "planta_pegatron_companion.xml")
NAMESPACE_PLANTA = "http://pegatron.com/planta"

# NodeIds del Companion
PLANTA_NODE_ID = 21  # EventNotifier Planta_Pegatron
ZONAS_NODE_ID = 22   # EventNotifier Zonas
REINICIAR_SISTEMA_ID = 23          # Método global Reiniciar_Sistema
ALARMA_GENERAL_ID = 25             # Boolean
ZONAS_EN_PELIGRO_ID = 26           # Int32
DISPARAR_ALARMA_ALEATORIA_ID = 27  # Método global Disparar_Alarma_Aleatoria

# Disparo automático de alarmas: espera aleatoria (segundos) entre disparos.
# None desactiva el disparo automático (solo queda el método manual).
INTERVALO_ALARMA_AUTO = (180, 300)

ZONAS = {
    "Zona1_Soldadura_SMT": {
        "nombre_servidor": "Zona1_Soldadura_SMT",
        "endpoint": "opc.tcp://0.0.0.0:4841/",
        "ruta_xml": RUTA_XML_PLANTA,
        "namespace_uri": NAMESPACE_PLANTA,
        "nodo_zona": 100,
        "nodo_activa": 101,
        "nodo_estado": 103,
        "nodo_parar_alarma": 104,
        "sensores": {
            "Temperatura_SMT": {"node_id": 111, "alarma_id": 115, "min": 12.0, "max": 35.0},
            "Gases_Flux": {"node_id": 121, "alarma_id": 125, "min": 0.0, "max": 1500.0},
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
    "Zona2_Almacen_MSD": {
        "nombre_servidor": "Zona2_Almacen_MSD",
        "endpoint": "opc.tcp://0.0.0.0:4842/",
        "ruta_xml": RUTA_XML_PLANTA,
        "namespace_uri": NAMESPACE_PLANTA,
        "nodo_zona": 200,
        "nodo_activa": 201,
        "nodo_estado": 203,
        "nodo_parar_alarma": 204,
        "sensores": {
            "Humedad_Almacen": {"node_id": 211, "alarma_id": 215, "min": 20.0, "max": 60.0},
            "Polvo_PM": {"node_id": 221, "alarma_id": 225, "min": 0.0, "max": 40.0},
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
    "Zona3_Sala_Testing": {
        "nombre_servidor": "Zona3_Sala_Testing",
        "endpoint": "opc.tcp://0.0.0.0:4843/",
        "ruta_xml": RUTA_XML_PLANTA,
        "namespace_uri": NAMESPACE_PLANTA,
        "nodo_zona": 300,
        "nodo_activa": 301,
        "nodo_estado": 303,
        "nodo_parar_alarma": 304,
        "sensores": {
            "Temperatura_Testing": {"node_id": 311, "alarma_id": 315, "min": 15.0, "max": 28.0},
            "Humedad_Testing": {"node_id": 321, "alarma_id": 325, "min": 30.0, "max": 70.0},
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
}

# Servidor Middleware integrado puerto 4840
MIDDLEWARE = {
    "nombre_servidor": "Planta_Pegatron",
    "endpoint": "opc.tcp://0.0.0.0:4840/",
    "ruta_xml": RUTA_XML_PLANTA,
    "namespace_uri": NAMESPACE_PLANTA,
    # La ventana del promedio movil N vive en logica_alarmas.N_LECTURAS
}