# syntax=docker/dockerfile:1
# Multi-stage, non-root. Includes g++ and a JDK so the judge can compile
# C++ and Java submissions. The same image runs the API (default CMD)
# and the polling worker (override command: python -m app.worker).

FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim AS runtime
RUN apt-get update \
 && apt-get install -y --no-install-recommends g++ default-jdk-headless curl \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --uid 10001 judge
COPY --from=builder /install /usr/local
WORKDIR /app
COPY app ./app
USER judge
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8000/health || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
