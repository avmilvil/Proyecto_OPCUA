# Pegatron – Sistema de supervisión ambiental mediante OPC UA

Proyecto de EORII. Simulación de una solución de integración industrial para supervisar las condiciones ambientales de tres zonas de manufactura.

## 1. Descripción del sistema

El sistema se organiza en tres capas:

- Campo: tres servidores OPC UA independientes simulan las mediciones de Soldadura SMT, Almacén MSD y Sala de Pruebas.
- Middleware: actúa como cliente de los tres servidores de campo y como servidor OPC UA para la visualización. Recibe cambios mediante DataChange, calcula medias móviles de cinco lecturas, evalúa alarmas y gestiona desconexiones y reconexiones.
- Visualización: Prosys OPC UA Browser permite explorar el modelo de información, consultar valores, eventos e históricos. FUXA constituye la interfaz de operación prevista para el sistema.

```text
Soldadura SMT (4841) ──┐
Almacén MSD   (4842) ──┼── Middleware (4840) ── Prosys / FUXA
Sala Testing  (4843) ──┘
```

## 2. Modelo de información

El archivo `xml/planta_pegatron_companion.xml` define un modelo común en formato NodeSet2 XML, con el espacio de nombres `http://pegatron.com/planta`. Se emplea una adaptación simplificada de tipos PA-DIM para organizar las señales analógicas; no constituye una implementación completa de dicha especificación.

```text
Planta_Pegatron
└── Zonas
    ├── Zona1_Soldadura_SMT
    ├── Zona2_Almacen_MSD
    └── Zona3_Sala_Testing
```

Cada zona contiene `Zona_Activa` (Boolean), un objeto `SignalSet` con sus señales, valores `Value` (Double), identificadores `SignalTag` y objetos de alarma. Las alarmas se notifican mediante eventos `ExclusiveLimitAlarmType`.

| Zona | Variable | Unidad | Rango configurado |
|---|---|---|---|
| SMT | Temperatura_SMT | °C | 12–35 |
| SMT | Gases_Flux | ppm | 0–1500 |
| MSD | Humedad_Almacen | % | 20–60 |
| MSD | Polvo_PM | µg/m³ | 0–40 |
| Testing | Temperatura_Testing | °C | 15–28 |
| Testing | Humedad_Testing | % | 30–70 |

Los rangos corresponden a la configuración de la simulación (`config.py`), no a límites industriales certificados.

## 3. Requisitos y configuración

- Python 3.10 (versión utilizada en las pruebas).
- Biblioteca `asyncua` 2.1.0.
- Prosys OPC UA Browser instalado.
- Docker y Docker Compose si se utiliza el dashboard FUXA mediante contenedores.

Descomprimir el proyecto en una carpeta local y abrir una terminal PowerShell en su raíz, donde se encuentra `config.py`. Crear un entorno virtual e instalar la dependencia:

```powershell
python -m venv venv_limpio
.\venv_limpio\Scripts\Activate.ps1
python -m pip install asyncua==2.1.0
```

Si PowerShell impide activar el entorno, se puede ejecutar directamente ` .\venv_limpio\Scripts\python.exe` en lugar de `python` (sin el espacio inicial). No es necesario modificar la política de ejecución del equipo.

Conservar la estructura de carpetas del proyecto, especialmente `comun/`, `zonas/`, `middleware/` y `xml/`. El archivo `config.py` contiene los endpoints, identificadores y rangos de las variables.

## 4. Puertos y endpoints locales

| Componente | Capa | Puerto | Endpoint |
|---|---|---|---|
| Middleware Planta_Pegatron | 2 | 4840 | `opc.tcp://localhost:4840/` |
| Zona1_Soldadura_SMT | 1 | 4841 | `opc.tcp://localhost:4841/` |
| Zona2_Almacen_MSD | 1 | 4842 | `opc.tcp://localhost:4842/` |
| Zona3_Sala_Testing | 1 | 4843 | `opc.tcp://localhost:4843/` |

Cada servidor utiliza un puerto distinto. Los servidores escuchan en `0.0.0.0` y los clientes locales se conectan mediante `localhost`. Para la supervisión integrada, Prosys se conecta al middleware.

## 5. Ejecución de la simulación

Abrir cuatro terminales en la raíz del proyecto y activar el entorno virtual en cada una. Ejecutar un comando por terminal, en este orden, manteniendo todos los procesos abiertos:

Terminal 1 – Soldadura SMT:

```powershell
python .\zonas\zona1_soldadura_smt.py
```

Terminal 2 – Almacén MSD:

```powershell
python .\zonas\zona2_almacen_msd.py
```

Terminal 3 – Sala de Pruebas:

```powershell
python .\zonas\zona3_sala_testing.py
```

Terminal 4 – Middleware:

```powershell
python .\middleware\servidor_middleware.py
```

Comprobar que el middleware carga el XML, escucha en el puerto 4840 y muestra la suscripción a las tres zonas. Las mediciones se actualizan aproximadamente cada dos segundos.

### Conexión con Prosys

1. Abrir Prosys OPC UA Browser y crear una conexión a `opc.tcp://localhost:4840/`.
2. Para la simulación local, utilizar el endpoint sin seguridad y acceso anónimo si están habilitados.
3. Desplegar `Objects > Planta_Pegatron > Zonas`.
4. Seleccionar una zona y acceder a `SignalSet` y al nodo `Value` de una señal.
5. Utilizar Data View para los valores, Event View para alarmas y History View para tendencias.

### Dashboard FUXA

Si la versión entregada incluye `Fuxa/docker-compose.yml`, abrir otra terminal y ejecutar:

```powershell
cd Fuxa
docker compose up -d
```

Consultar el puerto publicado con `docker compose ps` y abrir la dirección local correspondiente en el navegador. Utilizar el dashboard y la configuración OPC UA incluidos en la entrega. Si FUXA se ejecuta en Docker Desktop, el endpoint del middleware desde el contenedor puede requerir `opc.tcp://host.docker.internal:4840/` en lugar de `localhost`.

La configuración concreta del dashboard debe corresponder a la versión final incluida en la entrega.

## 6. Comprobación del funcionamiento

### Condición normal y alerta

Los servidores simulan valores ambientales y episodios anómalos aleatorios. Observar los valores en Data View y los mensajes del middleware. En Event View, suscribirse a una zona o a `Planta_Pegatron` para observar activaciones (severidad 700) y recuperaciones (severidad 100). La alarma se evalúa sobre la media móvil, no sobre una lectura aislada.

### Desconexión y recuperación

Detener una zona con Ctrl+C. El middleware detecta la pérdida de comunicación, marca la zona como inactiva y continúa supervisando las otras dos. Volver a ejecutar el servidor detenido y comprobar que el middleware recupera la suscripción sin reiniciarse.

### Históricos

Dejar funcionar el sistema durante al menos un minuto. En Prosys, seleccionar el nodo `Value` de una señal y añadirlo a History View. Elegir `Last: 1 minute`, `Raw Values`, `Timestamps: Source` y pulsar `Read`. Consultar las pestañas Value y Graph.

El middleware configura un máximo de 500 registros por variable y una antigüedad de una hora. Los datos se almacenan en memoria y se pierden al reiniciar el middleware. Los registros incluyen marcas temporales UTC y calidad OPC UA. Un valor inicial de cero puede corresponder a la inicialización, no a una medición real.

## 7. Cierre y solución de problemas

Cerrar Prosys y detener el middleware y los servidores de zona con Ctrl+C. Si se inició FUXA mediante Docker Compose, ejecutar `docker compose down` desde su carpeta.

| Síntoma | Solución |
|---|---|
| `Address already in use` | Cerrar la instancia anterior. En Windows, comprobar con `netstat -ano \| findstr :4840` (o el puerto afectado). |
| `ModuleNotFoundError: asyncua` | Activar el entorno virtual e instalar la dependencia. |
| El middleware no conecta | Comprobar que las zonas están iniciadas y que los puertos coinciden con `config.py`. |
| Prosys no muestra nodos | Revisar la conexión al puerto 4840. |
| No aparecen históricos | Esperar a que se generen registros y comprobar el intervalo de consulta y el nodo `Value`. |

## 8. Entrega

La entrega incluye el código fuente, los archivos XML y de configuración, la documentación técnica con las instrucciones de ejecución y el vídeo de demostración en condiciones normales y de alerta. Entregar los archivos directamente en la plataforma docente, sin enlaces a servicios de almacenamiento en la nube.