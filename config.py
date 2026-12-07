from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INTERVALO_SEGUNDOS = 2

# Modelo OPC UA unificado de toda la planta (SCRUM-30)
RUTA_XML_PLANTA = str(BASE_DIR / "xml" / "planta_pegatron_unificado.xml")
NAMESPACE_PLANTA = "http://pegatron.com/planta"

ZONAS = {
    "Zona1_Soldadura_SMT": {
        "nombre_servidor": "Zona1_Soldadura_SMT",
        "endpoint": "opc.tcp://0.0.0.0:4841/",
        "namespace_uri": NAMESPACE_PLANTA,
        "nodo_zona": 23,
        "nodo_activa": 26,
        "sensores": {
            "Temperatura_SMT": {"node_id": 37, "min": 20.0, "max": 30.0},
            "Gases_Flux": {"node_id": 42, "min": 400.0, "max": 1200.0},
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
    "Zona2_Almacen_MSD": {
        "nombre_servidor": "Zona2_Almacen_MSD",
        "endpoint": "opc.tcp://0.0.0.0:4842/",
        "namespace_uri": NAMESPACE_PLANTA,
        "nodo_zona": 24,
        "nodo_activa": 29,
        "sensores": {
            "Humedad_Almacen": {"node_id": 48, "min": 30.0, "max": 55.0},
            "Polvo_PM": {"node_id": 53, "min": 0.0, "max": 25.0},
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
    "Zona3_Sala_Testing": {
        "nombre_servidor": "Zona3_Sala_Testing",
        "endpoint": "opc.tcp://0.0.0.0:4843/",
        "namespace_uri": NAMESPACE_PLANTA,
        "nodo_zona": 25,
        "nodo_activa": 32,
        "sensores": {
            "Temperatura_Testing": {"node_id": 59, "min": 18.0, "max": 24.0},
            "Humedad_Testing": {"node_id": 64, "min": 40.0, "max": 60.0},
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
}