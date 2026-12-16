# 01 · Dashboard HMI web (FastAPI)

Sustituye a Prosys OPC UA Monitor como pantalla de operación. Muestra las 3
zonas industriales, sus 6 variables en tiempo real, el estado de alarma por zona
y global, y permite ejecutar los métodos de alarma.

## Componentes

| Archivo | Qué hace |
|---|---|
| `FastApi/cliente_hmi.py` | App FastAPI. Es **cliente OPC UA del Middleware (4840)**: lee el estado cada 2 s, se suscribe a los eventos de alarma y expone una API HTTP. Es autónomo (no importa `config.py`) porque el contexto de Docker es `FastApi/`. |
| `FastApi/index.html` | Dashboard (Tailwind). Consulta `GET /api/estado` cada 2 s y llama a los métodos por `POST`. |
| `FastApi/planta_pegatron.jpeg` | Imagen del mapa de la planta. |
| `FastApi/Dockerfile`, `docker-compose.yml` | Contenedor del HMI. |

## Qué sale del modelo companion

El HMI no tiene unidades ni límites escritos a mano; los lee del XML al conectar:

| Dato | Nodo companion |
|---|---|
| Valor (media móvil) | `AnalogSignal` (`N11`, `N21`) |
| Unidad | `EngineeringUnits` → `DisplayName` (`N12`, `N22`) |
| Rango del eje Y | `EURange` (`N13`, `N23`) |
| Líneas de límite (rojas discontinuas) | `HighLimit` / `LowLimit` de la alarma (`N17/N18`, `N27/N28`) |
| Estado de zona | `Estado_Alarma` (`N03`) |
| Estado global | `Alarma_General` (`i=25`), `Zonas_En_Peligro` (`i=26`) |
| Registro de eventos | Eventos `ExclusiveLimitAlarmType` emitidos desde cada zona (`N00`) |

## Estados visuales

| Estado | Color | Significado |
|---|---|---|
| `NORMAL` | verde | Sin alarmas activas |
| `ALARMA` | rojo, pin parpadeando | Alguna media fuera de límites y sin reconocer |
| `RECONOCIDA` | ámbar, sin parpadeo | Alarma activa pero reconocida con `Parar_Alarma` |
| `DESCONECTADO` | gris | Zona caída o HMI sin conexión con el Middleware (aparece un aviso arriba) |

## API HTTP

| Método | Ruta | Acción OPC UA |
|---|---|---|
| `GET` | `/` | Sirve el dashboard |
| `GET` | `/api/estado` | Estado cacheado: conexión, planta, zonas → variables (valor, unidad, rango, límites), últimos 20 eventos |
| `POST` | `/api/reiniciar-sistema` | `Planta_Pegatron.Reiniciar_Sistema` (`i=23`) |
| `POST` | `/api/zonas/{1-3}/parar-alarma` | `ZonaN.Parar_Alarma` (`N04`) |
| `POST` | `/api/disparar-alarma` | `Planta_Pegatron.Disparar_Alarma_Aleatoria` (`i=27`) |

Los `POST` devuelven `{"resultado": "<texto del OutputArgument>"}`; `503` si no hay
conexión con el Middleware, `502` si el método falla.

## Cómo arrancarlo

Con zonas y Middleware ya en marcha:

```bash
uv run uvicorn cliente_hmi:app --app-dir FastApi --port 8000
# abrir http://localhost:8000
```

Con Docker (zonas y Middleware en el host):

```bash
docker compose up --build
```

Variable de entorno `OPCUA_URL` (por defecto `opc.tcp://localhost:4840/`; en
`docker-compose.yml` apunta a `host.docker.internal`).
