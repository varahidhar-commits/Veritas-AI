FROM python:3.14-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY frontend/dist frontend/dist
COPY benchmark.json .
RUN python -m backend.demo
EXPOSE 8019
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8019"]
