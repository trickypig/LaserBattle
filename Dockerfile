FROM node:24-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --ignore-scripts --no-audit --no-fund
COPY server/ ./server/
COPY src/*.js ./src/
COPY test/multiplayer.test.js ./test/
USER node
RUN node --test test/multiplayer.test.js
CMD ["node", "server/start.js", "--match-only"]
