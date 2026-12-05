# frontend/Dockerfile
# React + TypeScript + Vite + TailwindCSS
FROM node:20-alpine

WORKDIR /app

# curl é usado pelo healthcheck
RUN apk add --no-cache curl

# Dependências npm
COPY package.json ./
RUN npm install

# Código do frontend
COPY . .

# Porta vinculada apenas ao loopback via docker-compose (127.0.0.1:5173:5173)
EXPOSE 5173

# Vite dev server escutando em todas as interfaces do container (acesse via 127.0.0.1:5173 do host)
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
