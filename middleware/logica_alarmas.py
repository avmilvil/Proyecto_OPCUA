
"""
SCRUM-26 - Lógica de promedios por zona y detección de alarmas (Middleware Planta_Pegatron).

Este archivo NO se conecta a OPC UA: solo recibe lecturas y devuelve resultados.
 - SCRUM-25 (suscripciones) llama a registrar_lectura() cada vez que llega un dato.
 - SCRUM-27 (exposición en Prosys) llama a calcular() y escribe el resultado en los nodos.
"""

# ---------------------------------------------------------------
# PARÁMETROS (lo único que hay que tocar para ajustar el comportamiento)
# ---------------------------------------------------------------

# N: cuántas de las últimas lecturas entran en la media
N_LECTURAS = 5

# Umbrales de peligro (provisionales, diccionario de variables del Sprint 1).
# Hay peligro si la media es MENOR que "min" o MAYOR que "max".
# None significa que ese lado no se vigila.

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


<<<<<<< HEAD
# ---------------------------------------------------------------
# 1. HISTORIAL: una lista de lecturas por cada variable de cada zona
# ---------------------------------------------------------------

def crear_historial():
    """Crea el historial vacío: {zona: {variable: [lista de lecturas]}}"""


# Lista de lecturas por cada variable de cada zona
def crear_historial():

    historial = {}
    for zona in UMBRALES:
        historial[zona] = {}
        for variable in UMBRALES[zona]:
            historial[zona][variable] = []
    return historial


def registrar_lectura(historial, zona, variable, valor):
    """
    Guarda una lectura nueva. Devuelve True si se guardó y False si se descartó.
    Solo se guardan las últimas N lecturas: si hay más, se borra la más antigua.
    """
    # Descartar lo que no es válido: zona/variable desconocida o valor que no es número

def registrar_lectura(historial, zona, variable, valor):

    if zona not in historial or variable not in historial[zona]:
        return False
    if valor is None or isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return False

    lista = historial[zona][variable]

    lista.append(float(valor))          # añadir al final
    if len(lista) > N_LECTURAS:         # si nos pasamos de N...
        lista.pop(0)                    # ...quitar la más antigua (la primera)
    return True


def vaciar_zona(historial, zona):
    """Borra las lecturas de una zona (por ejemplo, cuando Zona_Activa pasa a False)."""
    for variable in historial[zona]:
        historial[zona][variable] = []


# ---------------------------------------------------------------
# 2. MEDIA MÓVIL
# ---------------------------------------------------------------

def calcular_media(lista):
    """Media de la lista. Si está vacía devuelve None (todavía no hay datos)."""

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



# ---------------------------------------------------------------
# 3. ALARMAS DE UNA ZONA
# ---------------------------------------------------------------

def evaluar_zona(zona, medias):
    """
    Recibe la zona y un diccionario {variable: media}.
    Devuelve (Estado_Alarma, Mensaje_Alerta).
    Estados: "NORMAL", "PELIGRO" o "SIN_DATOS" (si aún no hay ninguna lectura).
    """

# ALARMAS DE UNA ZONA
def evaluar_zona(zona, medias):

    avisos = []
    hay_datos = False

    for variable in UMBRALES[zona]:
        media = medias[variable]
        if media is None:

            continue                     # esta variable aún no tiene lecturas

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



# ---------------------------------------------------------------
# 4. RESULTADO COMPLETO (lo que se publica en el Middleware)
# ---------------------------------------------------------------

def calcular(historial):
    """
    Devuelve un diccionario con todo lo que hay que publicar:
    {
      "Zona3_Sala_Testing": {
          "Temperatura_Testing_Media": 21.3, "Humedad_Testing_Media": 50.1,
          "Estado_Alarma": "NORMAL", "Mensaje_Alerta": "Todo normal"},
      ...,
      "Planta_Global": {"Alarma_General": False, "Zonas_En_Peligro": 0}
    }
    """


#RESULTADO COMPLETO
def calcular(historial):

    resultado = {}
    zonas_en_peligro = 0

    for zona in UMBRALES:

        # Media de cada variable de la zona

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