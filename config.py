from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INTERVALO_SEGUNDOS = 2

# *XML unificados con Companion Specification
RUTA_XML_PLANTA = str(BASE_DIR / "xml" / "planta_pegatron_companion.xml")
NAMESPACE_PLANTA = "http://pegatron.com/planta"

# *NodeIds del Companion 
PLANTA_NODE_ID = 21    # *EventNotifier Planta_Pegatron
ZONAS_NODE_ID = 22     # *eVENTnOTIFIER Zonas

ZONAS = {
    "Zona1_Soldadura_SMT": {
        "nombre_servidor": "Zona1_Soldadura_SMT",
        "endpoint": "opc.tcp://0.0.0.0:4841/",
        "ruta_xml": RUTA_XML_PLANTA,
        "namespace_uri": NAMESPACE_PLANTA,
        "nodo_zona" : 100,
        "nodo_activa": 101,
        "sensores": {
            "Temperatura_SMT": {"node_id": 111, "alarma_id": 115},
            "Gases_Flux": {"node_id": 121, "alarma_id":125 },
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
        "sensores": {
            "Humedad_Almacen": {"node_id": 211, "alarma_id": 215},
            "Polvo_PM": {"node_id": 221, "alarma_id": 225 },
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
        "sensores": {
            "Temperatura_Testing": {"node_id": 311, "alarma_id": 315},
            "Humedad_Testing": {"node_id": 321, "alarma_id": 325 },
        },
        "intervalo_segundos": INTERVALO_SEGUNDOS,
    },
}

# *Servidor Middleware integrado puerto 4840
MIDDLEWARE = {
    "nombre_servidor": "Planta_Pegatron",
    "endpoint" : "opc.tcp://0.0.0.0:4840/",
    "ruta_xml" : RUTA_XML_PLANTA,
    "namesppace_uri": NAMESPACE_PLANTA,
    #! La ventana del promedio movil N vive en logica_alarmas.N_LECTURAS
}