FROM nginxinc/nginx-unprivileged:1.27-alpine

# Unprivileged nginx runs as a non-root user and listens on 8080.
COPY index.html app.js styles.css /usr/share/nginx/html/
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 8080
