# Build context is the repository root (see compose.yaml), so that infra/nginx/ is reachable.
#
# Stage "dev": dependencies and sources; reused by the frontend-test and e2e services.
FROM node:24-slim AS dev
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ .

# Stage "build": production bundle.
FROM dev AS build
RUN npm run build

# Stage "runtime": static files and reverse proxy on the same origin (research R9).
FROM nginx:1.29-alpine AS runtime
COPY infra/nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist/frontend/browser /usr/share/nginx/html
EXPOSE 80
