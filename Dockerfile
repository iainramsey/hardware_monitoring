FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
        lm-sensors \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/

WORKDIR /app/src

EXPOSE 8000

# --privileged required at runtime for hardware sensor access:
#   docker run --privileged -p 8000:8000 hardware-monitor
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
