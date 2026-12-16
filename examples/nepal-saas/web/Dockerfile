FROM node:22-alpine
WORKDIR /app
COPY package.json .
RUN npm install --no-fund
COPY . .
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build
USER node
CMD ["npm","start"]
