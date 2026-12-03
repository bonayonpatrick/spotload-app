FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PORT=10000 WEB_CONCURRENCY=2

WORKDIR /app

# aria2 downloads the converted audio
RUN apt-get update && apt-get install -y --no-install-recommends aria2 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

RUN useradd --create-home appuser
USER appuser

# gthread: requests mostly wait on the network. The long timeout covers conversion + download,
# and the larger request line fits the track data that is sent in the URL.
CMD ["sh", "-c", "exec gunicorn app.api:app --bind 0.0.0.0:${PORT} --worker-class gthread --threads 4 --timeout 120 --limit-request-line 8190 --access-logfile - --error-logfile - --capture-output --log-level ${LOG_LEVEL:-info}"]
