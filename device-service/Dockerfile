FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app/device-service

COPY device-service/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY proto/device.proto /app/proto/device.proto
RUN python -m grpc_tools.protoc \
    -I /app/proto \
    --python_out=/app/device-service \
    --grpc_python_out=/app/device-service \
    /app/proto/device.proto

COPY device-service/app ./app

EXPOSE 50051

CMD ["python", "-m", "app.server"]
