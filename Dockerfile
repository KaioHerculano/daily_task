FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_VERSION=2.3.3 \
    POETRY_HOME="/opt/poetry" \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_NO_INTERACTION=1

ENV PATH="$POETRY_HOME/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl netcat-openbsd libpango-1.0-0 libpangoft2-1.0-0 shared-mime-info fonts-dejavu-core \
    && curl -sSL https://install.python-poetry.org | python3 - \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml poetry.lock* /app/

RUN poetry install --no-root

COPY . /app/

# Configura o Entrypoint
COPY entrypoint.sh /usr/local/bin/

RUN sed -i 's/\r$//g' /usr/local/bin/entrypoint.sh \
    && chmod +x /usr/local/bin/entrypoint.sh \
    && addgroup --system appgroup \
    && adduser --system --ingroup appgroup appuser \
    && mkdir -p /app/media/avatars /app/static /app/staticfiles \
    && chown -R appuser:appgroup /app

USER appuser

EXPOSE 8002

ENTRYPOINT ["entrypoint.sh"]
