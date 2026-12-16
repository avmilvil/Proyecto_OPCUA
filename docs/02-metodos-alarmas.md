# 02 · Métodos de alarma: `Reiniciar_Sistema` y `Parar_Alarma`

Dos métodos OPC UA sencillos, definidos en el modelo companion e implementados
en el Middleware (`middleware/servidor_middleware.py`). Se pueden llamar desde el
dashboard o desde cualquier cliente OPC UA (Prosys, UaExpert…).

## Método 1 · `Reiniciar_Sistema` (global)

- **Nodo:** `Planta_Pegatron/Reiniciar_Sistema` — `ns=1;i=23` (antes `Gestionar_Alarmas`).
- **Salida:** `Resultado` (String).
- **Qué hace**, para cada zona:
  1. Llama al método interno `Reiniciar_Zona` del servidor de zona → deja de generar valores anómalos.
  2. Limpia alarmas, historial de la media móvil y el reconocimiento.
  3. Si la zona estaba en alarma, emite un evento `"<zona> normalizada"` (severidad 100).
- **Resultado:** todas las zonas vuelven a `NORMAL` en el siguiente ciclo (≈2 s).
- **Dashboard:** botón **Reiniciar sistema** de la cabecera.

## Método 2 · `Parar_Alarma` (por zona)

- **Nodo:** `ZonaN/Parar_Alarma` — `ns=1;i=104`, `204`, `304`.
- **Salida:** `Resultado` (String).
- **Qué hace:** *reconoce* (silencia) la alarma de esa zona:
  - La zona pasa de `ALARMA` a `RECONOCIDA` (ámbar, sin parpadeo).
  - Emite un evento `"<zona>: alarma reconocida"` (severidad 100).
  - **No** corrige la causa: la anomalía sigue hasta `Reiniciar_Sistema`.
  - Si salta una alarma nueva en esa zona (otra variable), vuelve a `ALARMA`.
  - Si la zona no tiene alarmas, devuelve `"<zona> no tiene alarmas activas"` sin hacer nada.
- **Dashboard:** botón **Parar alarma** en la ficha de cada zona (solo activo en `ALARMA`).

## Flujo típico

```
NORMAL ──(anomalía)──> ALARMA ──Parar_Alarma──> RECONOCIDA ──Reiniciar_Sistema──> NORMAL
                          └─────────────────Reiniciar_Sistema──────────────────────┘
```

## Lógica (pura, testeable)

En `middleware/logica_alarmas.py`:

- `crear_reconocidas()` — estado de reconocimiento por zona.
- `zona_en_alarma(alarmas, zona)`.
- `estado_zona(alarmas, reconocidas, zona, conectada)` → `NORMAL | ALARMA | RECONOCIDA | DESCONECTADO`.

Probado en `middleware/test_logica_alarmas.py` (caso 5).

## Métodos internos de los servidores de zona

Los servidores de zona (`comun/servidor_base.py`) añaden en tiempo de ejecución
`Reiniciar_Zona` y `Forzar_Anomalia`. Son comunicación interna entre capas (los
llama el Middleware), **no** forman parte del modelo companion que ven los clientes.
