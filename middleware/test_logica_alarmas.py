import logica_alarmas as la

ZONA = "Zona3_Sala_Testing"


def probar(titulo, temperaturas, humedades):
    print("=" * 60)
    print(titulo)
    historial = la.crear_historial()
    alarmas = la.crear_alarmas()

    for i in range(len(temperaturas)):
        lecturas = [("Temperatura_Testing", temperaturas[i]),
                    ("Humedad_Testing", humedades[i])]
        for variable, valor in lecturas:
            evento = la.procesar_lectura(historial, alarmas, ZONA, variable, valor)
            if evento is not None:
                print(f"  lectura {i + 1}: EVENTO -> {evento['Message']}"
                      f" | activa={evento['ActiveState']} limite={evento['LimitState']}"
                      f" severidad={evento['Severity']}")

    resultado = la.calcular(historial, alarmas)
    print("  Medias:", f"{resultado[ZONA]['Temperatura_Testing_Media']:.1f} °C,",
          f"{resultado[ZONA]['Humedad_Testing_Media']:.1f} %")
    print("  Alarmas activas al final:", resultado[ZONA]["Alarmas_Activas"])


probar("1) Todo normal (no salta ningún evento)",
       [22, 21, 23, 22, 21], [50, 51, 49, 50, 52])

probar("2) Temperatura sube y se queda alta (un evento al activarse, no se repite)",
       [22, 25, 30, 33, 34, 34], [50, 50, 50, 50, 50, 50])

probar("3) Humedad baja y luego se recupera (evento al activarse y evento al volver a normal)",
       [22] * 12, [50, 25, 20, 15, 10, 10, 40, 60, 60, 60, 60, 60])

probar("4) Un pico suelto no dispara alarma (la media absorbe el pico)",
       [21, 21, 21, 21, 40], [50, 50, 50, 50, 50])


def probar_reconocimiento():
    print("=" * 60)
    print("5) Parar_Alarma: ALARMA -> RECONOCIDA -> NORMAL al recuperarse")
    historial = la.crear_historial()
    alarmas = la.crear_alarmas()
    reconocidas = la.crear_reconocidas()

    assert la.estado_zona(alarmas, reconocidas, ZONA, conectada=False) == "DESCONECTADO"
    assert la.estado_zona(alarmas, reconocidas, ZONA, conectada=True) == "NORMAL"

    for _ in range(5):
        la.procesar_lectura(historial, alarmas, ZONA, "Temperatura_Testing", 40)
    assert la.estado_zona(alarmas, reconocidas, ZONA, True) == "ALARMA"

    reconocidas[ZONA] = True  # lo que hace el método Parar_Alarma
    assert la.estado_zona(alarmas, reconocidas, ZONA, True) == "RECONOCIDA"

    for _ in range(5):
        la.procesar_lectura(historial, alarmas, ZONA, "Temperatura_Testing", 20)
    assert la.estado_zona(alarmas, reconocidas, ZONA, True) == "NORMAL"
    print("  OK: DESCONECTADO / NORMAL / ALARMA / RECONOCIDA / NORMAL")


probar_reconocimiento()