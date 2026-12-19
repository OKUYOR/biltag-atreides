# Derleme klasörü web/ olmalıdır: docker build ./web
FROM node:24-slim AS derleme
WORKDIR /uygulama
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Yalnızca arayüzü arka uçsuz göstermek için: --build-arg NEXT_PUBLIC_SAHTE_VERI=1
ARG NEXT_PUBLIC_SAHTE_VERI=
ENV NEXT_PUBLIC_SAHTE_VERI=$NEXT_PUBLIC_SAHTE_VERI
RUN npm run build

FROM node:24-slim
WORKDIR /uygulama
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
COPY --from=derleme --chown=node:node /uygulama/.next/standalone ./
USER node
EXPOSE 3000
# BACKEND_ADRES çalışırken verilir, imaja yazılmaz.
CMD ["node", "server.js"]
