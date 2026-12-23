# Proyecto OPC UA · Planta Pegatron

Monitorización de 3 zonas industriales con OPC UA y un dashboard web.
Esta guía explica cómo ejecutarlo desde cero.

## 1. Requisitos

Necesitas tener instalado:

- **Git**
- **uv**
- **Docker Desktop**

Se puede comprobar de la siguiente manera:

```bash
git --version
uv --version
docker --version
```

En caso de no tener instaladas estas dependencias

### Instalar uv

**Windows** (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**macOS / Linux**:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Cierra y vuelve a abrir la terminal, y comprueba con `uv --version`.
No hace falta instalar Python: uv descarga la versión que necesita el proyecto.

### Instalar Docker

1. Descarga **Docker Desktop**
2. Instálalo y **ábrelo**.
3. Comprueba con `docker --version`.

## 2. Descargar el proyecto

```bash
git clone https://github.com/avmilvil/Proyecto_OPCUA.git
cd Proyecto_OPCUA
```

## 3. Instalar las dependencias

Desde la carpeta del proyecto:

```bash
uv sync
```

## 4. Arrancar el proyecto

Se necesitan **4 terminales** abiertas en la carpeta del proyecto, una por componente.
Arráncalas **en este orden** y espera a ver `Escuchando en…` antes de abrir la siguiente.

**Terminal 1** · Zona 1 (Soldadura SMT):

```bash
uv run zonas/zona1_soldadura_smt.py
```

**Terminal 2** · Zona 2 (Almacén MSD):

```bash
uv run zonas/zona2_almacen_msd.py
```

**Terminal 3** · Zona 3 (Sala de Testing):

```bash
uv run zonas/zona3_sala_testing.py
```

**Terminal 4** · Middleware:

```bash
uv run middleware/servidor_middleware.py
```

Cuando las 4 estén en marcha, arranca el dashboard con Docker (en una quinta terminal):

```bash
docker compose up --build
```

La primera vez tarda un poco porque construye la imagen.

## 5. Abrir el dashboard

Abre en el navegador: **http://localhost:8000**

Deberías ver las 3 zonas en verde (**NORMAL**) y las gráficas moviéndose.

## 6. Probarlo

| Botón                              | Qué hace                                                            |
| ----------------------------------- | -------------------------------------------------------------------- |
| **Disparar alarma aleatoria** | Provoca una alarma en una zona al azar (tarda unos 10 s en aparecer) |
| **Parar alarma**              | Reconoce la alarma de esa zona (pasa a ámbar)                       |
| **Reiniciar sistema**         | Devuelve todas las zonas a la normalidad                             |

## 7. Parar todo

- En cada una de las 4 terminales: `Ctrl + C`.
- Dashboard: `Ctrl + C` en su terminal y luego `docker compose down`.
