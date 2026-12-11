# Multi-Stage Hardened Dockerfile for Cloud FinOps Sentinel
# Author: Shruti Bawase

FROM python:3.13-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.13-slim AS runtime

LABEL org.opencontainers.image.title="cloud-finops-sentinel" \
      org.opencontainers.image.description="Multi-Cloud FinOps Discovery, P95 Rightsizing, Auto-Scheduling & Shift-Left Governance" \
      org.opencontainers.image.authors="Shruti Bawase <shrutibawase01@gmail.com>" \
      org.opencontainers.image.version="1.0.0" \
      org.opencontainers.image.source="https://github.com/shrutibawase/cloud-finops-sentinel"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH="/app" \
    FINOPS_PORT="9105"

RUN groupadd --gid 10001 finops && \
    useradd --uid 10001 --gid finops --shell /sbin/nologin --create-home finops

WORKDIR /app

COPY --from=builder /install /usr/local
COPY --chown=finops:finops . /app

USER 10001:10001

EXPOSE 9105

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:9105/healthz', timeout=3)"

CMD ["python", "-c", "import os; from sentinel.metrics_exporter import serve_finops_http; serve_finops_http('0.0.0.0', int(os.environ.get('FINOPS_PORT', '9105'))).serve_forever()"]
