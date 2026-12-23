"""HMI web de Planta Pegatron.

FastAPI actúa como cliente OPC UA del Middleware (puerto 4840) y sirve el
dashboard (index.html). Todo lo que muestra sale del modelo companion:
valores (AnalogSignal), unidades (EngineeringUnits), rangos (EURange),
límites de alarma (HighLimit/LowLimit), estado de zona (Estado_Alarma) y
estado global (Alarma_General / Zonas_En_Peligro).

Es autónomo (no importa config.py) porque el contexto Docker es FastApi/.
"""

import asyncio
import logging
import os
from collections import deque
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from asyncua import Client, ua
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

OPCUA_URL = os.getenv("OPCUA_URL", "opc.tcp://localhost:4840/")
NAMESPACE_PLANTA = "http://pegatron.com/planta"
INTERVALO_LECTURA = 2
BASE_DIR = Path(__file__).resolve().parent

logging.getLogger("asyncua").setLevel(logging.CRITICAL)

# NodeIds del companion (xml/planta_pegatron_companion.xml)
PLANTA_ID = 21
REINICIAR_SISTEMA_ID = 23
ALARMA_GENERAL_ID = 25
ZONAS_EN_PELIGRO_ID = 26
DISPARAR_ALARMA_ID = 27

# Por zona N: N00 objeto, N01 Zona_Activa, N03 Estado_Alarma, N04 Parar_Alarma.
# Por señal S (N10, N20): S+1 AnalogSignal, S+2 EngineeringUnits, S+3 EURange,
# S+5 alarma (S+7 HighLimit, S+8 LowLimit).
ZONAS = {
    1: {"nombre": "Zona1_Soldadura_SMT", "titulo": "Zona 1 · Soldadura SMT",
        "senales": {"Temperatura_SMT": 110, "Gases_Flux": 120}},
    2: {"nombre": "Zona2_Almacen_MSD", "titulo": "Zona 2 · Almacén MSD",
        "senales": {"Humedad_Almacen": 210, "Polvo_PM": 220}},
    3: {"nombre": "Zona3_Sala_Testing", "titulo": "Zona 3 · Sala de Testing",
        "senales": {"Temperatura_Testing": 310, "Humedad_Testing": 320}},
}


def ahora_iso():
    return datetime.now(timezone.utc).isoformat()


class EstadoHMI:
    """Caché del último estado leído del Middleware."""

    def __init__(self):
        self.client: Client | None = None
        self.idx: int | None = None
        self.conectado = False
        self.error: str | None = None
        self.actualizado: str | None = None
        self.alarma_general = False
        self.zonas_en_peligro = 0
        self.zonas = {
            n: {"activa": False, "estado": "DESCONECTADO",
                "variables": {var: {"valor": None} for var in z["senales"]}}
            for n, z in ZONAS.items()
        }
        self.eventos = deque(maxlen=20)

    def nodo(self, i):
        return self.client.get_node(ua.NodeId(i, self.idx))

    def marcar_desconectado(self, error):
        self.conectado = False
        self.error = error
        for z in self.zonas.values():
            z["estado"] = "DESCONECTADO"
            z["activa"] = False
            for v in z["variables"].values():
                v["valor"] = None


estado = EstadoHMI()


class ManejadorEventos:
    def event_notification(self, event):
        texto = event.Message.Text if event.Message is not None else ""
        hora = event.Time.isoformat() if getattr(event, "Time", None) else ahora_iso()
        estado.eventos.appendleft({
            "hora": hora,
            "origen": str(event.SourceName or ""),
            "mensaje": texto,
            "severidad": int(event.Severity or 0),
        })


async def leer_metadatos_companion():
    """Unidades, rangos y límites de cada señal, leídos una vez al conectar."""
    for n, zona in ZONAS.items():
        datos = estado.zonas[n]["variables"]
        for var, base in zona["senales"].items():
            eu = await estado.nodo(base + 2).read_value()
            rango = await estado.nodo(base + 3).read_value()
            alto = await estado.nodo(base + 7).read_value()
            bajo = await estado.nodo(base + 8).read_value()
            datos[var].update({
                "unidad": eu.DisplayName.Text if eu is not None else "",
                "rango": [rango.Low, rango.High],
                "limites": {"bajo": bajo, "alto": alto},
            })


async def leer_estado():
    estado.alarma_general = bool(await estado.nodo(ALARMA_GENERAL_ID).read_value())
    estado.zonas_en_peligro = int(await estado.nodo(ZONAS_EN_PELIGRO_ID).read_value())
    for n, zona in ZONAS.items():
        base = n * 100
        z = estado.zonas[n]
        z["activa"] = bool(await estado.nodo(base + 1).read_value())
        z["estado"] = str(await estado.nodo(base + 3).read_value())
        for var, senal in zona["senales"].items():
            dv = await estado.nodo(senal + 1).read_data_value(raise_on_bad_status=False)
            ok = dv.StatusCode is None or dv.StatusCode.is_good()
            z["variables"][var]["valor"] = dv.Value.Value if ok and dv.Value else None
    estado.actualizado = ahora_iso()


async def bucle_opcua():
    """Conecta al Middleware, lee cada 2 s y reconecta si se cae."""
    while True:
        try:
            async with Client(url=OPCUA_URL) as client:
                estado.client = client
                estado.idx = await client.get_namespace_index(NAMESPACE_PLANTA)
                await leer_metadatos_companion()

                sub = await client.create_subscription(500, ManejadorEventos())
                for n in ZONAS:
                    await sub.subscribe_events(estado.nodo(n * 100).nodeid)

                estado.conectado = True
                estado.error = None
                print(f"[HMI] Conectado a {OPCUA_URL} (ns={estado.idx})")

                while True:
                    await leer_estado()
                    await asyncio.sleep(INTERVALO_LECTURA)
                    await client.check_connection()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            detalle = f"{type(exc).__name__}: {exc}".strip(": ")
            estado.marcar_desconectado(detalle)
            print(f"[HMI] Middleware no disponible ({detalle}). Reintentando en 3 s...")
            await asyncio.sleep(3)


async def llamar_metodo(padre_id, metodo_id):
    if not estado.conectado:
        raise HTTPException(503, "Sin conexión con el Middleware OPC UA")
    try:
        resultado = await estado.nodo(padre_id).call_method(ua.NodeId(metodo_id, estado.idx))
    except Exception as exc:
        raise HTTPException(502, f"Error al llamar al método OPC UA: {exc}")
    # Los métodos devuelven un único argumento de salida String (OutputArguments del companion)
    if isinstance(resultado, list):
        resultado = resultado[0] if resultado else ""
    if isinstance(resultado, ua.Variant):
        resultado = resultado.Value
    return {"resultado": str(resultado)}


@asynccontextmanager
async def lifespan(app):
    tarea = asyncio.create_task(bucle_opcua())
    yield
    tarea.cancel()
    await asyncio.gather(tarea, return_exceptions=True)


app = FastAPI(title="HMI Planta Pegatron", lifespan=lifespan)


@app.get("/")
async def index():
    return FileResponse(BASE_DIR / "index.html")


@app.get("/planta_pegatron.jpeg")
async def imagen_planta():
    return FileResponse(BASE_DIR / "planta_pegatron.jpeg")


@app.get("/api/estado")
async def api_estado():
    return {
        "conectado": estado.conectado,
        "error": estado.error,
        "actualizado": estado.actualizado,
        "planta": {
            "alarma_general": estado.alarma_general,
            "zonas_en_peligro": estado.zonas_en_peligro,
        },
        "zonas": [
            {
                "id": n,
                "nombre": z["nombre"],
                "titulo": z["titulo"],
                "activa": estado.zonas[n]["activa"],
                "estado": estado.zonas[n]["estado"],
                "variables": [
                    {"id": var, **estado.zonas[n]["variables"][var]} for var in z["senales"]
                ],
            }
            for n, z in ZONAS.items()
        ],
        "eventos": list(estado.eventos),
    }


@app.post("/api/reiniciar-sistema")
async def api_reiniciar_sistema():
    return await llamar_metodo(PLANTA_ID, REINICIAR_SISTEMA_ID)


@app.post("/api/zonas/{zona}/parar-alarma")
async def api_parar_alarma(zona: int):
    if zona not in ZONAS:
        raise HTTPException(404, f"Zona {zona} no existe")
    return await llamar_metodo(zona * 100, zona * 100 + 4)


@app.post("/api/disparar-alarma")
async def api_disparar_alarma():
    return await llamar_metodo(PLANTA_ID, DISPARAR_ALARMA_ID)
