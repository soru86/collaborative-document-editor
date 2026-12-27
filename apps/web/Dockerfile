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
RUN apk add --no-cache nginx gettext
COPY --from=build /app /app
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY docker-start.sh /docker-start.sh
RUN mkdir -p /usr/share/nginx/html \
    && cp -R /app/dist/. /usr/share/nginx/html/ \
    && mkdir -p /run/nginx /etc/nginx/http.d \
    && chmod +x /docker-start.sh
EXPOSE 80
CMD ["/docker-start.sh"]
