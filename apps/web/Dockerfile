FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Keep the Node toolchain in the runtime image so the Compose gate can run
# `npm run typecheck` and `npm run test` inside the web service.
FROM node:22-alpine
WORKDIR /app
RUN apk add --no-cache nginx
COPY --from=build /app /app
COPY nginx.conf /etc/nginx/http.d/default.conf
RUN mkdir -p /usr/share/nginx/html \
    && cp -R /app/dist/. /usr/share/nginx/html/ \
    && mkdir -p /run/nginx
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
