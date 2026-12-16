# Documentación del proyecto · Planta Pegatron OPC UA

Cada feature del proyecto tiene su propio documento. **Regla:** cada vez que se
cambia o añade una feature, se actualiza (o se crea) su documento aquí y se
añade una línea al registro de cambios de abajo.

| # | Feature | Documento |
|---|---|---|
| 01 | Dashboard HMI web (FastAPI + index.html) | [01-dashboard-hmi.md](01-dashboard-hmi.md) |
| 02 | Métodos de alarma: `Reiniciar_Sistema` y `Parar_Alarma` | [02-metodos-alarmas.md](02-metodos-alarmas.md) |
| 03 | Disparo de alarmas en una zona aleatoria (manual y automático) | [03-trigger-alarma-aleatoria.md](03-trigger-alarma-aleatoria.md) |
| 04 | Migración de FUXA a FastAPI | [04-migracion-fuxa-fastapi.md](04-migracion-fuxa-fastapi.md) |
| 05 | Modelo companion (NodeIds) | [05-modelo-companion.md](05-modelo-companion.md) |

## Arquitectura en una línea

```
Zonas 4841/4842/4843  ──(suscripción)──>  Middleware 4840  ──(cliente OPC UA)──>  HMI FastAPI :8000  ──(HTTP)──>  navegador
   (simulan sensores)                    (medias, alarmas,                        (/api/estado,
                                          eventos, métodos)                        /api/... métodos)
```

## Registro de cambios

| Fecha | Cambio | Docs |
|---|---|---|
| 2026-12-16 | Dashboard HMI con FastAPI, métodos `Reiniciar_Sistema` / `Parar_Alarma`, trigger de alarma aleatoria, alarmas automáticas espaciadas (180–300 s), retirada de FUXA, corrección de la emisión de eventos de alarma en el Middleware | 01–05 |
