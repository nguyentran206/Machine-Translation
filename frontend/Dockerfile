FROM node:20-alpine AS build
WORKDIR /repo
COPY frontend/package*.json ./frontend/
WORKDIR /repo/frontend
RUN npm ci
WORKDIR /repo
COPY frontend ./frontend
COPY data ./data
WORKDIR /repo/frontend
ARG NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_BASE_URL=${NEXT_PUBLIC_API_BASE_URL}
RUN npm run build
EXPOSE 3000
CMD ["npm","run","start"]
