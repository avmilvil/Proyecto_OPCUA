FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir asyncua==2.2.0 fastapi uvicorn
COPY cliente_hmi.py index.html planta_pegatron.jpeg ./
# Endpoint del Middleware OPC UA (docker-compose lo apunta al host)
ENV OPCUA_URL=opc.tcp://localhost:4840/ \
    PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn", "cliente_hmi:app", "--host", "0.0.0.0", "--port", "8000"]
