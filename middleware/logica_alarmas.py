
#Las últimas lecturas entran en la media
N_LECTURAS = 5

UMBRALES = {
    "Zona1_Soldadura_SMT": {
        "Temperatura_SMT": {"min": 12.0, "max": 35.0, "unidad": "°C"},
        "Gases_Flux": {"min": None, "max": 1500.0, "unidad": "ppm"},
    },
    "Zona2_Almacen_MSD": {
        "Humedad_Almacen": {"min": 20.0, "max": 60.0, "unidad": "%"},
        "Polvo_PM": {"min": None, "max": 40.0, "unidad": "µg/m³"},
    },
    "Zona3_Sala_Testing": {
        "Temperatura_Testing": {"min": 15.0, "max": 28.0, "unidad": "°C"},
        "Humedad_Testing": {"min": 30.0, "max": 70.0, "unidad": "%"},
    },
}



# Lista de lecturas por cada variable de cada zona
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

def vaciar_zona(historial, zona):
    for variable in historial[zona]:
        historial[zona][variable] = []

# MEDIA MÓVIL
def calcular_media(lista):
    if len(lista) == 0:
        return None
    return sum(lista) / len(lista)


# ALARMAS DE UNA ZONA
def evaluar_zona(zona, medias):
    avisos = []
    hay_datos = False

    for variable in UMBRALES[zona]:
        media = medias[variable]
        if media is None:
            continue
        hay_datos = True

        limites = UMBRALES[zona][variable]
        unidad = limites["unidad"]
        if limites["max"] is not None and media > limites["max"]:
            avisos.append(f"{variable} alta: {media:.1f} {unidad} (límite {limites['max']} {unidad})")
        elif limites["min"] is not None and media < limites["min"]:
            avisos.append(f"{variable} baja: {media:.1f} {unidad} (límite {limites['min']} {unidad})")

    if not hay_datos:
        return "SIN_DATOS", "Sin lecturas válidas"
    if len(avisos) > 0:
        return "PELIGRO", "; ".join(avisos)
    return "NORMAL", "Todo normal"



#RESULTADO COMPLETO
def calcular(historial):
    resultado = {}
    zonas_en_peligro = 0

    for zona in UMBRALES:
        medias = {}
        for variable in UMBRALES[zona]:
            medias[variable] = calcular_media(historial[zona][variable])

        estado, mensaje = evaluar_zona(zona, medias)

        resultado[zona] = {}
        for variable in medias:
            resultado[zona][variable + "_Media"] = medias[variable]
        resultado[zona]["Estado_Alarma"] = estado
        resultado[zona]["Mensaje_Alerta"] = mensaje

        if estado == "PELIGRO":
            zonas_en_peligro = zonas_en_peligro + 1

    resultado["Planta_Global"] = {
        "Alarma_General": zonas_en_peligro > 0,
        "Zonas_En_Peligro": zonas_en_peligro,
    }
    return resultado
