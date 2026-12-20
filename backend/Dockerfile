FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app/backend

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY proto/device.proto /app/proto/device.proto
RUN python -m grpc_tools.protoc \
    -I /app/proto \
    --python_out=/app/backend \
    --grpc_python_out=/app/backend \
    /app/proto/device.proto

COPY backend/app ./app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
