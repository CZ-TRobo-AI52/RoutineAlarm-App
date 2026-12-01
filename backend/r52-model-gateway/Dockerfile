FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app
COPY server.py /app/server.py

RUN useradd --system --uid 10001 --no-create-home r52
USER 10001:10001

EXPOSE 8080
CMD ["python", "/app/server.py"]
