"""PRUEBA 4: zona desactivada (Zona_Activa=False) y servidor de zona caído."""
from utilidades import Entorno, comprobar, ejecutar

Z2 = "Zona2_Almacen_MSD"


async def main():
    async with Entorno() as e:
        await comprobar("Arranque correcto", e.ventana_llena)

        await e.zonas[Z2].activar(False)
        await comprobar("Zona 2 marcada como inactiva", lambda: not e.estado[Z2]["activa"])
        await comprobar("Se vacía su historial",
                        lambda: all(len(l) == 0 for l in e.historial[Z2].values()))

        await e.zonas[Z2].apagar()
        await comprobar("Zona 2 marcada como desconectada", lambda: not e.estado[Z2]["conectada"], 30)
        await comprobar("Las otras dos siguen conectadas",
                        lambda: e.estado["Zona1_Soldadura_SMT"]["conectada"]
                        and e.estado["Zona3_Sala_Testing"]["conectada"])
        del e.zonas[Z2]  # ya está apagada

ejecutar(main)
