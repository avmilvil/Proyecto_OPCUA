# 05 · Modelo companion (NodeIds)

Archivo: `xml/planta_pegatron_companion.xml` · namespace `http://pegatron.com/planta`
(en los servidores queda como `ns=3`, porque antes se carga el stub de PADIM).
Todos los servidores (zonas y Middleware) cargan el XML completo. Los NodeIds
numéricos se repiten en `config.py` y en `FastApi/cliente_hmi.py`: si se cambian
aquí, hay que cambiarlos allí también.

`uv run validar_xmls_unificado.py` comprueba la estructura (check 6 = nodos del HMI).

## Planta

| NodeId | BrowseName | Clase | Uso |
|---|---|---|---|
| 21 | `Planta_Pegatron` | Object (EventNotifier) | Raíz |
| 22 | `Zonas` | Object (EventNotifier) | Contenedor de zonas |
| 23 | `Reiniciar_Sistema` | Method → 24 OutputArguments | [02](02-metodos-alarmas.md) |
| 25 | `Alarma_General` | Variable Boolean | Lo escribe el Middleware |
| 26 | `Zonas_En_Peligro` | Variable Int32 | Lo escribe el Middleware |
| 27 | `Disparar_Alarma_Aleatoria` | Method → 28 OutputArguments | [03](03-trigger-alarma-aleatoria.md) |

## Zona N (N = 1, 2, 3 → base 100, 200, 300)

| NodeId | BrowseName | Clase | Uso |
|---|---|---|---|
| N00 | `ZonaN_…` | Object (EventNotifier) | Emite los eventos de alarma |
| N01 | `Zona_Activa` | Variable Boolean | Lo escribe el servidor de zona |
| N02 | `SignalSet` | Object (PADIM `SignalSetType`) | |
| N03 | `Estado_Alarma` | Variable String | `NORMAL / ALARMA / RECONOCIDA / DESCONECTADO`, lo escribe el Middleware |
| N04 | `Parar_Alarma` | Method → N05 OutputArguments | [02](02-metodos-alarmas.md) |
| N10, N20 | `<Señal>` | Object (PADIM `AnalogSignalType`) | Una por variable |
| N11, N21 | `AnalogSignal` | Variable Double, histórica | Valor (en el Middleware: media móvil) |
| N12, N22 | `EngineeringUnits` | EUInformation | Unidad |
| N13, N23 | `EURange` | Range | Rango del eje |
| N14, N24 | `SignalTag` | String | |
| N15, N25 | `Alarma_<Señal>` | Object `ExclusiveLimitAlarmType` | |
| N17/N18, N27/N28 | `HighLimit` / `LowLimit` | Double | Límites de alarma |

> Los límites también están en `config.ZONAS` (simuladores) y en
> `middleware/logica_alarmas.UMBRALES` (evaluación). Si se cambia un límite hay que
> cambiar los tres sitios.
