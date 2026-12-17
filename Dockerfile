FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SAFEHER_DB_PATH=/var/lib/safeher/safeher.db

WORKDIR /srv/safeher

COPY backend/requirements-live.txt /tmp/requirements-live.txt

RUN pip install --no-cache-dir -r /tmp/requirements-live.txt \
 && useradd --system --no-create-home --uid 10001 safeher \
 && install -d -o safeher -g safeher /var/lib/safeher

COPY backend ./backend
COPY frontend/safeher-demo.html ./frontend/safeher-demo.html
COPY frontend/live ./frontend/live
COPY bengaluru_road_graph.graphml ./
COPY module-b/models/risk_scores.csv ./module-b/models/risk_scores.csv

COPY module-b/recent_data/demo_coverage.json ./module-b/recent_data/demo_coverage.json
COPY module-b/recent_data/demo_incidents.csv ./module-b/recent_data/demo_incidents.csv

WORKDIR /srv/safeher/backend

USER safeher

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
