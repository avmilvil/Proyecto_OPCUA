import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from comun.servidor_base import iniciar_servidor_zona
from config import ZONAS

ZONA2 = ZONAS["Zona2_Almacen_MSD"]

if __name__ == "__main__":
    try:
        asyncio.run(iniciar_servidor_zona(ZONA2))
    except KeyboardInterrupt:
        pass
