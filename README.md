# Proyecto OPC UA
## Puertos y endpoints locales

Todos los servidores OPC UA se ejecutan en la misma máquina (`localhost`)
y cada uno usa un puerto único y fijo para evitar conflictos de red.

### Tabla de endpoints

| Componente | Capa | Puerto | Endpoint OPC UA |
|---|---|---|---|
| Middleware Planta_Pegatron | 2 | 4840 | `opc.tcp://localhost:4840` |
| Zona1_Soldadura_SMT | 1 | 4841 | `opc.tcp://localhost:4841` |
| Zona2_Almacen_MSD | 1 | 4842 | `opc.tcp://localhost:4842` |
| Zona3_Sala_Testing | 1 | 4843 | `opc.tcp://localhost:4843` |
| HMI web (FastAPI) | 3 | 8000 (HTTP) | `http://localhost:8000` — cliente de 4840 |
| Validador del XML (`validar_xmls_unificado.py`) | test | 4849 | `opc.tcp://127.0.0.1:4849/pegatron/test` (temporal) |

### Reglas de uso

1. **Un puerto, un servidor.** Ningún puerto puede compartirse entre componentes.
2. **Los puertos no se cambian** sin avisar al equipo y actualizar este README.
3. **Los clientes (HMI web, Prosys) se conectan únicamente a `opc.tcp://localhost:4840`** (Middleware).
4. **El Middleware se conecta como cliente** a los endpoints 4841, 4842 y 4843.
5. Los servidores de zona escuchan en `opc.tcp://0.0.0.0:<puerto>/` y los clientes
   se conectan usando `opc.tcp://localhost:<puerto>`.

### Orden de arranque

1. Zona1_Soldadura_SMT (4841)
2. Zona2_Almacen_MSD (4842)
3. Zona3_Sala_Testing (4843)
4. Middleware (4840)
5. HMI web: `uv run uvicorn cliente_hmi:app --app-dir FastApi --port 8000`
   (o `docker compose up --build`) y abrir `http://localhost:8000`.
   Prosys OPC UA Browser/Monitor sigue funcionando contra 4840 si se necesita.

> El Middleware va después de las zonas porque necesita que existan para suscribirse.

### Documentación

Cada feature está documentada en [`docs/`](docs/README.md).

### Comprobar que un puerto está libre

- Windows: `netstat -ano | findstr :4841`
- Linux/macOS: `lsof -i :4841`

Si el comando devuelve una línea, el puerto está ocupado por otro proceso.

### Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `Address already in use` | Puerto ocupado por otra instancia | Cerrar el proceso anterior o revisar con netstat/lsof |
| El Middleware no conecta | Zonas no iniciadas | Arrancar primero los tres servidores de zona |
| Prosys no muestra nodos | Endpoint equivocado | Usar `opc.tcp://localhost:4840` |
