FROM node:22-slim

WORKDIR /app

RUN corepack enable && corepack prepare pnpm@latest --activate

COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

COPY . .
RUN pnpm build

EXPOSE 5173

CMD ["sh", "-c", "pnpm preview --host 0.0.0.0 --port ${PORT:-5173}"]
