FROM node:22-bookworm-slim AS frontend
WORKDIR /build
RUN npm install --global pnpm@11.25.0
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY index.html vite.config.js ./
COPY src ./src
COPY public ./public
ENV VITE_DEMO_MODE=false VITE_API_URL=
RUN pnpm build

FROM python:3.13-slim AS application
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements-production.txt requirements-lock.txt ./
RUN pip install --no-cache-dir -r requirements-production.txt
COPY . .
COPY --from=frontend /build/dist /app/dist
RUN DJANGO_SETTINGS_MODULE=config.build_settings python manage.py collectstatic --noinput && groupadd --system sasa && useradd --system --gid sasa --home-dir /app sasa && chown -R sasa:sasa /app
USER sasa
EXPOSE 8000
CMD ["gunicorn","config.wsgi:application","--bind","0.0.0.0:8000","--workers","3","--timeout","60","--access-logfile","-","--error-logfile","-"]
