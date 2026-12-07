from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INTERVALO_SEGUNDOS = 2

RUTA_XML_PLANTA = str(BASE_DIR / "xml" / "planta_pegatron.xml")
NAMESPACE_PLANTA = "http://pegatron.com/planta"

ZONAS = {
    "Zona1_Soldadura_SMT": {
        "nombre_servidor": "Zona1_Soldadura_SMT",
        "endpoint": "opc.tcp://0.0.0.0:4841/",
        "ruta_xml": RUTA_XML_PLANTA,
        "namespace_uri": NAMESPACE_PLANTA,
        "nodo_activa": 14,
        "sensores": {
            "Temperatura_SMT": {"node_id": 15, "min": 20.0, "max": 30.0},
            "Gases_Flux": {"node_id": 16, "min": 400.0, "max": 1200.0},
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
    "Zona2_Almacen_MSD": {
        "nombre_servidor": "Zona2_Almacen_MSD",
        "endpoint": "opc.tcp://0.0.0.0:4842/",
        "ruta_xml": RUTA_XML_PLANTA,
        "namespace_uri": NAMESPACE_PLANTA,
        "nodo_activa": 17,
        "sensores": {
            "Humedad_Almacen": {"node_id": 18, "min": 30.0, "max": 55.0},
            "Polvo_PM": {"node_id": 19, "min": 0.0, "max": 25.0},
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
    "Zona3_Sala_Testing": {
        "nombre_servidor": "Zona3_Sala_Testing",
        "endpoint": "opc.tcp://0.0.0.0:4843/",
        "ruta_xml": RUTA_XML_PLANTA,
        "namespace_uri": NAMESPACE_PLANTA,
        "nodo_activa": 20,
        "sensores": {
            "Temperatura_Testing": {"node_id": 21, "min": 18.0, "max": 24.0},
            "Humedad_Testing": {"node_id": 22, "min": 40.0, "max": 60.0},
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
}