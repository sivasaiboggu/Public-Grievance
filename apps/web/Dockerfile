FROM node:24-slim
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm install -g pnpm@11.25.0
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json ./apps/web/package.json
COPY apps/mobile/package.json ./apps/mobile/package.json
COPY packages/api-client ./packages/api-client
RUN pnpm install --frozen-lockfile --filter @grievancegrid/web...
COPY apps/web ./apps/web
ENV GG_API_ORIGIN=http://api:8000
RUN pnpm --filter @grievancegrid/web build --webpack
USER node
WORKDIR /app/apps/web
EXPOSE 3000
CMD ["./node_modules/.bin/next", "start", "--hostname", "0.0.0.0"]
