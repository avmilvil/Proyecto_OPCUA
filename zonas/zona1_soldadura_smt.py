import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from comun.servidor_base import iniciar_servidor_zona
from config import ZONAS

ZONA1 = ZONAS["Zona1_Soldadura_SMT"]

if __name__ == "__main__":
    try:
        asyncio.run(iniciar_servidor_zona(ZONA1))
    except KeyboardInterrupt:
        pass