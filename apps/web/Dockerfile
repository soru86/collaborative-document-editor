FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Local Compose image (`target: dev`): keeps the Node toolchain, source, and tests
# so `npm run typecheck` and `npm run test` work inside the web service.
FROM node:22-alpine AS dev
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

# Nginx and the built site only: no Node, source, or tests.
# Keep this stage last. Render cannot select a target, so it builds the final stage.
FROM alpine:3.22 AS production
RUN apk add --no-cache nginx gettext
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY docker-start.sh /docker-start.sh
RUN mkdir -p /run/nginx /etc/nginx/http.d \
    && chmod +x /docker-start.sh
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["/docker-start.sh"]
