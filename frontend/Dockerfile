FROM node:lts-alpine

# Manteniamo NODE_ENV=development per la dev mode con Vite
ENV NODE_ENV=development

WORKDIR /usr/src/app

# Copia solo i manifest dei pacchetti
COPY package*.json ./

# Installa TUTTE le dipendenze (incluse devDependencies come Vite)
RUN npm install

# Copia il codice sorgente
COPY . .

# Cambia la proprietà della cartella per l'utente 'node'
RUN chown -R node /usr/src/app

USER node

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]