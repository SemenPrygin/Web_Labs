FROM nginx:1.28-alpine
RUN apk add --no-cache openssl
COPY default.conf.template /etc/nginx/templates/default.conf.template
COPY 05-local-tls.sh /docker-entrypoint.d/
RUN chmod +x /docker-entrypoint.d/05-local-tls.sh
COPY static/ /usr/share/nginx/html/
