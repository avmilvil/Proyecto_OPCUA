"""PRUEBA 1: con valores normales no salta ninguna alarma."""
from utilidades import Entorno, comprobar, ejecutar


async def main():
    async with Entorno() as e:
        await comprobar("Llegan lecturas de las 6 variables", e.ventana_llena)
        await comprobar("Ninguna zona en peligro",
                        lambda: e.resumen()["Planta_Global"]["Zonas_En_Peligro"] == 0)

ejecutar(main)
