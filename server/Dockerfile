# Oku — server del 文通. © 2026 Giorgio Berti — tutti i diritti riservati.
# docker build -t oku-server server && docker run -p 8787:8787 -v oku-dati:/app/server/dati oku-server
FROM node:24-alpine
WORKDIR /app/server
COPY oku-server.mjs .
ENV OKU_PORTA=8787 OKU_DB=/app/server/dati/oku.sqlite
RUN mkdir -p dati && chown node:node dati
VOLUME /app/server/dati
EXPOSE 8787
USER node
CMD ["node", "oku-server.mjs"]
