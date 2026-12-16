# 03 · Disparo de alarmas en una zona aleatoria

## Manual: método `Disparar_Alarma_Aleatoria`

- **Nodo:** `Planta_Pegatron/Disparar_Alarma_Aleatoria` — `ns=1;i=27`.
- **Salida:** `Resultado` (String) con el nombre de la zona elegida.
- **Qué hace:**
  1. Elige al azar una zona **conectada, activa, sin alarma y sin anomalía ya forzada**.
  2. Llama al método interno `Forzar_Anomalia` de su servidor de zona.
  3. La zona empieza a generar valores un 15–35 % por encima del máximo.
  4. En ≈10 s (la media móvil de 5 lecturas cruza el límite) la zona pasa a `ALARMA`
     y el Middleware emite los eventos de alarma.
- Si no hay ninguna zona disponible devuelve `"Ninguna zona disponible para disparar una alarma"`.
- **Dashboard:** botón **Disparar alarma aleatoria** de la cabecera.

## Automático y espaciado en el tiempo

Antes, cada servidor de zona entraba en anomalía él solo cada ≈45 s (ciclo fijo).
Eso se ha **eliminado**: ahora la anomalía solo empieza cuando el Middleware lo pide.

El Middleware tiene una tarea que, tras una espera aleatoria, ejecuta el mismo
disparo que el método manual:

```python
# config.py
INTERVALO_ALARMA_AUTO = (180, 300)  # segundos (aleatorio entre 3 y 5 min)
# INTERVALO_ALARMA_AUTO = None      # desactiva el disparo automático
```

Una zona en anomalía sigue así hasta que se ejecuta `Reiniciar_Sistema`; mientras
tanto no se vuelve a elegir. Si el servidor de zona se reinicia (arranca sin
anomalía) vuelve a ser elegible.
