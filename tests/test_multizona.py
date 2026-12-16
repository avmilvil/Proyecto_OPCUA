"""PRUEBA 3: las 6 alarmas a la vez en las 3 zonas y recuperación."""
from utilidades import Entorno, comprobar, ejecutar, valor_normal

VALORES_ALTOS = {
    "Zona1_Soldadura_SMT": {"Temperatura_SMT": 42.0, "Gases_Flux": 2000.0},
    "Zona2_Almacen_MSD": {"Humedad_Almacen": 95.0, "Polvo_PM": 95.0},
    "Zona3_Sala_Testing": {"Temperatura_Testing": 48.0, "Humedad_Testing": 90.0},
}


async def main():
    async with Entorno() as e:
        await comprobar("Arranque correcto", e.ventana_llena)

        for zona, valores in VALORES_ALTOS.items():
            e.zonas[zona].valores.update(valores)
        await comprobar("Las 6 alarmas activas",
                        lambda: sum(len(e.resumen()[z]["Alarmas_Activas"]) for z in VALORES_ALTOS) == 6)
        await comprobar("3 zonas en peligro",
                        lambda: e.resumen()["Planta_Global"]["Zonas_En_Peligro"] == 3)

        for zona, valores in VALORES_ALTOS.items():
            for variable in valores:
                e.zonas[zona].valores[variable] = valor_normal(zona, variable)
        await comprobar("Recuperación: 0 zonas en peligro",
                        lambda: e.resumen()["Planta_Global"]["Zonas_En_Peligro"] == 0)

ejecutar(main)
