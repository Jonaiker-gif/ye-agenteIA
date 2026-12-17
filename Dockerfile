FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY agent-ui/package.json agent-ui/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY agent-ui/ ./
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM python:3.14-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends libstdc++6 ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=frontend /usr/local/bin/node /usr/local/bin/node
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend/
COPY knowledge/ ./knowledge/
COPY --from=frontend /build/.next/standalone ./agent-ui/
COPY --from=frontend /build/.next/static ./agent-ui/.next/static/
COPY scripts/start-cloud.sh ./scripts/start-cloud.sh
RUN useradd --create-home ye && chown -R ye:ye /app
USER ye
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 \
    AGENT_API_URL=http://127.0.0.1:7777 HOSTNAME=0.0.0.0 PORT=10000
EXPOSE 10000
CMD ["bash", "scripts/start-cloud.sh"]
