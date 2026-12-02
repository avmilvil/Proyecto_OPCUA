from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INTERVALO_SEGUNDOS = 2

ZONAS = {
    "Zona1_Soldadura_SMT": {
        "nombre_servidor": "Zona1_Soldadura_SMT",
        "endpoint": "opc.tcp://0.0.0.0:4841/",
        "ruta_xml": str(BASE_DIR / "xml" / "zona1_SMT.xml"),
        "namespace_uri": "http://pegatron.com/zona1",
        "nodo_activa": 1102,
        "sensores": {
            "Temperatura_SMT": {"node_id": 1101, "min": 20.0, "max": 30.0},
            "Gases_Flux": {"node_id": 1103, "min": 400.0, "max": 1200.0},
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
    "Zona2_Almacen_MSD": {
        "nombre_servidor": "Zona2_Almacen_MSD",
        "endpoint": "opc.tcp://0.0.0.0:4842/",
        "ruta_xml": str(BASE_DIR / "xml" / "zona2_almacen.xml"),
        "namespace_uri": "http://pegatron.com/zona2",
        "nodo_activa": 1102,
        "sensores": {
            "Humedad_Almacen": {"node_id": 1101, "min": 30.0, "max": 55.0},
            "Polvo_PM": {"node_id": 1103, "min": 0.0, "max": 25.0},
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
    "Zona3_Sala_Testing": {
        "nombre_servidor": "Zona3_Sala_Testing",
        "endpoint": "opc.tcp://0.0.0.0:4843/",
        "ruta_xml": str(BASE_DIR / "xml" / "zona3_testing.xml"),
        "namespace_uri": "http://pegatron.com/zona3",
        "nodo_activa": 1102,
        "sensores": {
            "Temperatura_Testing": {"node_id": 1101, "min": 18.0, "max": 24.0},
            "Humedad_Testing": {"node_id": 1103, "min": 40.0, "max": 60.0},
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
}