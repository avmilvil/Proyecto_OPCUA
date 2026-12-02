import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from comun.servidor_base import iniciar_servidor_zona
from config import ZONAS

ZONA3 = ZONAS[ "Zona3_Sala_Testing"]

if __name__ == "__main__":
    try:
        asyncio.run(iniciar_servidor_zona(ZONA3))
    except KeyboardInterrupt:
        pass
