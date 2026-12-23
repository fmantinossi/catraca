# A versao da imagem e a de @playwright/test em package.json precisam ser iguais.
FROM mcr.microsoft.com/playwright:v1.66.1-noble
WORKDIR /e2e
COPY package.json package-lock.json ./
RUN npm ci
