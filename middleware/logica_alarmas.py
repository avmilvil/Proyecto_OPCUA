# las últimas lecturas que entran en media
N_LECTURAS = 5
SEVERIDAD = 700


UMBRALES = {
    "Zona1_Soldadura_SMT": {
        "Temperatura_SMT": {"min": 12.0, "max": 35.0, "unidad": "°C"},
        "Gases_Flux": {"min": 0.0, "max": 1500.0, "unidad": "ppm"},
    },
    "Zona2_Almacen_MSD": {
        "Humedad_Almacen": {"min": 20.0, "max": 60.0, "unidad": "%"},
        "Polvo_PM": {"min": 0.0, "max": 40.0, "unidad": "µg/m³"},
    },
    "Zona3_Sala_Testing": {
        "Temperatura_Testing": {"min": 15.0, "max": 28.0, "unidad": "°C"},
        "Humedad_Testing": {"min": 30.0, "max": 70.0, "unidad": "%"},
    },
}

#estructura vacía de lecturas por zona y variable.
def crear_historial():
    historial = {}
    for zona in UMBRALES:
        historial[zona] = {}
        for variable in UMBRALES[zona]:
            historial[zona][variable] = []
    return historial

def registrar_lectura(historial, zona, variable, valor):
    if zona not in historial or variable not in historial[zona]:
        return False
    if valor is None or isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return False

    lista = historial[zona][variable]
    lista.append(float(valor))
    if len(lista) > N_LECTURAS:
        lista.pop(0)
    return True

def vaciar_zona(historial, zona, alarmas=None):
    for variable in historial[zona]:
        historial[zona][variable] = []
        if alarmas is not None:
            alarmas[zona][variable] = None

# MEDIA MÓVIL
def calcular_media(lista):
    if len(lista) == 0:
        return None
    return sum(lista) / len(lista)

# Inicializa el estado de alarmas de todas las variables a None
def crear_alarmas():
    alarmas = {}
    for zona in UMBRALES:
        alarmas[zona] = {}
        for variable in UMBRALES[zona]:
            alarmas[zona][variable] = None
    return alarmas

# Alarmas reconocidas (Parar_Alarma) por zona: False al inicio
def crear_reconocidas():
    return {zona: False for zona in UMBRALES}

def zona_en_alarma(alarmas, zona):
    return any(estado is not None for estado in alarmas[zona].values())

# Estado visible de la zona: NORMAL | ALARMA | RECONOCIDA | DESCONECTADO
def estado_zona(alarmas, reconocidas, zona, conectada):
    if not conectada:
        return "DESCONECTADO"
    if not zona_en_alarma(alarmas, zona):
        return "NORMAL"
    if reconocidas[zona]:
        return "RECONOCIDA"
    return "ALARMA"

def comprobar_limites(zona, variable, valor):
    limites = UMBRALES[zona][variable]
    if limites["max"] is not None and valor > limites["max"]:
        return "High"
    if limites["min"] is not None and valor < limites["min"]:
        return "Low"
    return None

# Genera un evento OPC UA solo cuando cambia el estado de la alarma.
def evaluar_alarma(alarmas, zona, variable, valor):
    if valor is None:
        return None

    anterior = alarmas[zona][variable]
    nuevo = comprobar_limites(zona, variable, valor)
    if nuevo == anterior:
        return None
    alarmas[zona][variable] = nuevo

    unidad = UMBRALES[zona][variable]["unidad"]
    if nuevo == "High":
        limite = UMBRALES[zona][variable]["max"]
        mensaje = f"{variable} alta: {valor:.1f} {unidad} (límite {limite} {unidad})"
    elif nuevo == "Low":
        limite = UMBRALES[zona][variable]["min"]
        mensaje = f"{variable} baja: {valor:.1f} {unidad} (límite {limite} {unidad})"
    else:
        mensaje = f"{variable} vuelve a la normalidad: {valor:.1f} {unidad}"

    return {
        "SourceName": zona,
        "ConditionName": "Alarma_" + variable,
        "ActiveState":  nuevo is not None,
        "LimitState": nuevo,
        "Severity": SEVERIDAD,
        "Message": mensaje,
    }

# Registra la lectura y evalúa la alarma sobre la media o el valor directo.
def procesar_lectura(historial, alarmas, zona, variable, valor):
    if not registrar_lectura(historial, zona, variable, valor):
        return None

    media = calcular_media(historial[zona][variable])
    return evaluar_alarma(alarmas, zona, variable, media)

# RESULTADO COMPLETO 
def calcular(historial, alarmas):
    resultado = {}
    zonas_en_peligro = 0

    for zona in UMBRALES:
        resultado[zona] = {}
        activas = []
        for variable in UMBRALES[zona]:
            resultado[zona][variable + "_Media"] = calcular_media(historial[zona][variable])
            if alarmas[zona][variable] is not None:
                activas.append("Alarma_" + variable)
        resultado[zona]["Alarmas_Activas"] = activas

        if len(activas) > 0:
            zonas_en_peligro = zonas_en_peligro + 1

    resultado["Planta_Global"] = {
        "Alarma_General": zonas_en_peligro > 0,
        "Zonas_En_Peligro": zonas_en_peligro,
    }
    return resultado
