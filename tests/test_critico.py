"""PRUEBA 2: temperatura alta en la Zona 1 y vuelta a la normalidad."""
from utilidades import Entorno, comprobar, ejecutar

Z1 = "Zona1_Soldadura_SMT"


async def main():
    async with Entorno() as e:
        await comprobar("Arranque sin alarmas",
                        lambda: e.ventana_llena() and not e.resumen()["Planta_Global"]["Alarma_General"])

        e.zonas[Z1].valores["Temperatura_SMT"] = 42.0
        await comprobar("Salta Alarma_Temperatura_SMT",
                        lambda: e.resumen()[Z1]["Alarmas_Activas"] == ["Alarma_Temperatura_SMT"])
        await comprobar("Hay exactamente 1 zona en peligro",
                        lambda: e.resumen()["Planta_Global"]["Zonas_En_Peligro"] == 1)

        e.zonas[Z1].valores["Temperatura_SMT"] = 24.0
        await comprobar("La alarma se desactiva",
                        lambda: not e.resumen()["Planta_Global"]["Alarma_General"])

ejecutar(main)
