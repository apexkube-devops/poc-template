# syntax=docker/dockerfile:1
# Builder: install pinned dependencies and the app into a virtual environment.
FROM python:3.15-slim AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /build
RUN python -m venv /opt/venv
COPY requirements.txt .
RUN /opt/venv/bin/pip install -r requirements.txt
COPY pyproject.toml .
COPY src ./src
RUN /opt/venv/bin/pip install --no-deps .

# Runtime: only the venv, run as a numeric non-root user.
FROM python:3.15-slim
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} \
    PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080
COPY --from=builder /opt/venv /opt/venv
# Numeric UID so Kubernetes can verify runAsNonRoot
USER 10001
EXPOSE 8080
CMD ["python", "-m", "app"]
