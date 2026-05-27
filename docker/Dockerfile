# ── Stage 1: build ──────────────────────────────────────────────────────────
FROM node:20-alpine AS builder

WORKDIR /app

# Install dependencies (all, including devDeps needed by the build)
COPY package.json package-lock.json ./
RUN npm ci

# Copy source and build
COPY . .
RUN npm run build


# ── Stage 2: runtime ────────────────────────────────────────────────────────
FROM node:20-alpine AS runtime

WORKDIR /app

# Production dependencies only
COPY package.json package-lock.json ./
RUN npm ci --omit=dev

# Copy compiled output from builder
COPY --from=builder /app/dist ./dist

# Port the HTTP server listens on (overridable at runtime)
ENV PORT=3001

# Disable the localhost preview-server; chart rendering still works via /mcp
# and the Open WebUI /render endpoint. The preview server writes temp files to
# the OS temp dir and binds to 127.0.0.1 – neither is useful inside a
# container whose localhost is not reachable by MCP clients.
ENV MCP_DASHBOARDS_DISABLE_PREVIEW=1

EXPOSE 3001

CMD ["node", "dist/index.js"]
