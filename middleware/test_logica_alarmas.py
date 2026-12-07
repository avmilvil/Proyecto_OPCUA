import logica_alarmas as la

Z3 = "Zona3_Sala_Testing"


def probar(titulo, temperaturas, humedades):
    historial = la.crear_historial()

    # Metemos las lecturas inventadas, como si llegaran del servidor
    for t in temperaturas:
        la.registrar_lectura(historial, Z3, "Temperatura_Testing", t)
    for h in humedades:
        la.registrar_lectura(historial, Z3, "Humedad_Testing", h)

    # Le pedimos a la lógica que calcule
    r = la.calcular(historial)

    print("=== " + titulo + " ===")
    print("Lecturas de temperatura:", temperaturas)
    print("Lecturas de humedad:    ", humedades)
    print("Media temperatura:", r[Z3]["Temperatura_Testing_Media"])
    print("Media humedad:    ", r[Z3]["Humedad_Testing_Media"])
    print("Estado_Alarma:    ", r[Z3]["Estado_Alarma"])
    print("Mensaje_Alerta:   ", r[Z3]["Mensaje_Alerta"])
    print("Zonas_En_Peligro: ", r["Planta_Global"]["Zonas_En_Peligro"])
    print("Alarma_General:   ", r["Planta_Global"]["Alarma_General"])
    print()


probar("1. Todo normal", [21, 22, 23, 22, 21], [50, 52, 51, 49, 50])
probar("2. Temperatura demasiado alta (límite 28)", [29, 30, 31, 30, 32], [50, 52, 51, 49, 50])
probar("3. Humedad demasiado baja (límite 30)", [21, 22, 23, 22, 21], [25, 24, 26, 25, 24])
probar("4. Un solo pico: la media lo suaviza", [21, 21, 21, 21, 40], [50, 50, 50, 50, 50])
probar("5. Sin lecturas todavía", [], [])