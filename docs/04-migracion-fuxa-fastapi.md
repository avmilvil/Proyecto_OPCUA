# 04 · Migración de FUXA a FastAPI

## Antes

- Carpeta `Fuxa/` con un `docker-compose.yml` de FUXA, un proyecto
  (`dashboard_pegatron.json`) y un `index.html` incrustado en FUXA.
- `FastApi/index.html` dependía del runtime de FUXA: `socket.io`,
  `GET /api/project` (mapear tags) y `POST /api/alarms/ack`.
- `FastApi/cliente_hmi.py` era una copia del Middleware sin app FastAPI: el
  contenedor no podía arrancar (`uvicorn cliente_hmi:app`).

## Cambios

| Zona del código | Cambio |
|---|---|
| `Fuxa/` | Eliminada (ya borrada en el working tree). |
| `FastApi/cliente_hmi.py` | Reescrito como app FastAPI + cliente OPC UA (ver [01](01-dashboard-hmi.md)). |
| `FastApi/index.html` | Sin `socket.io` ni APIs de FUXA; polling a `/api/estado`. Mismo diseño. Corregida la ruta de la imagen (`.jpeg`). |
| `FastApi/Dockerfile` | Copia solo `cliente_hmi.py`, `index.html` y la imagen; variable `OPCUA_URL`. |
| `docker-compose.yml` | `OPCUA_URL=opc.tcp://host.docker.internal:4840/`. |
| `xml/planta_pegatron_companion.xml` | `Gestionar_Alarmas` (añadido para FUXA) → `Reiniciar_Sistema`; nuevos nodos del HMI (ver [05](05-modelo-companion.md)). |
| `middleware/servidor_middleware.py` | Métodos `Reiniciar_Sistema`, `Parar_Alarma`, `Disparar_Alarma_Aleatoria`; escribe `Estado_Alarma`, `Alarma_General`, `Zonas_En_Peligro`. Se quitó el `Reiniciar_Zona` que se añadía a las zonas del Middleware. |
| `comun/servidor_base.py` | Quitada la anomalía automática cada ≈45 s; añadido `Forzar_Anomalia`. |
| `pyproject.toml` | Dependencias `fastapi` y `uvicorn`. |

Se mantienen (útiles y estándar, aunque se añadieron con FUXA): los
`SourceTimestamp/ServerTimestamp` de cada `DataValue` y los eventos de severidad
100 al normalizar una zona.

## Bug corregido: los eventos de alarma no se emitían

`cliente_zonas.ManejadorZona` llamaba a `la.procesar_lectura`, que actualiza el
diccionario `alarmas` compartido. Cuando después el bucle del Middleware llamaba a
`evaluar_alarma`, el estado ya había cambiado y no detectaba la transición, así
que **nunca emitía el evento OPC UA**. Ahora el Middleware arranca el cliente con
`evaluar=False` (solo registra lecturas) y la evaluación + emisión de eventos se
hace en un único sitio. `cliente_zonas.py` ejecutado solo sigue evaluando como antes.

## Pendiente

- `FastApi/fuxa_data/` (bases de datos de ejecución de FUXA, sin versionar) ya no
  se usa; se puede borrar.
- Los scripts de `tests_pegatron/` usan una API antigua de `logica_alarmas`
  (`calcular(historial)`, `Estado_Alarma`) y no funcionan sin actualizarlos.
