FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir fastapi uvicorn pydantic httpx python-dotenv PyYAML
EXPOSE 8000
CMD ["uvicorn","cineagent.api:app","--host","0.0.0.0","--port","8000","--no-access-log"]
