FROM python:3.13-slim

ARG GIT_REVISION=unavailable

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_ENV=production \
    PRODUCT_FOLDER=/catalogue \
    INTAKE_ROOT=/intake \
    TAXONOMY_ROOT=/taxonomy

# Image labels are not visible inside a container without host Docker access.
ENV APP_GIT_REVISION=${GIT_REVISION}

WORKDIR /app

RUN addgroup --system app && adduser --system --ingroup app app

COPY requirements.txt ./
RUN apt-get update && \
    apt-get install --yes --no-install-recommends gosu && \
    rm -rf /var/lib/apt/lists/* && \
    pip install --no-cache-dir --requirement requirements.txt && \
    rm -rf /var/log/apt/* /var/log/dpkg.log /var/log/alternatives.log

COPY --chown=root:root --chmod=0555 app ./app
COPY --chown=root:root --chmod=0555 migrations ./migrations
RUN --mount=type=bind,source=scripts/check_source.py,target=/tmp/check_source.py python /tmp/check_source.py
COPY --chown=root:root --chmod=0444 config.py run.py ./
COPY --chown=root:root docker/entrypoint.sh /usr/local/bin/docker-entrypoint.sh

RUN mkdir -p /app/instance /catalogue && \
    chown -R app:app /app/instance /catalogue && \
    chmod 0755 /usr/local/bin/docker-entrypoint.sh

EXPOSE 7485

ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
CMD ["python", "-m", "app.runtime", "gunicorn", "--workers", "1", "--threads", "4", "--bind", "0.0.0.0:7485", "--access-logfile", "-", "--error-logfile", "-", "run:app"]
