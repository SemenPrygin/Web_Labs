#!/bin/sh
set -eu

tls=/etc/nginx/tls
if [ ! -s "$tls/cert.pem" ] || [ ! -s "$tls/key.pem" ]; then
    mkdir -p "$tls"
    umask 077
    openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 365 \
        -keyout "$tls/key.pem" -out "$tls/cert.pem" \
        -subj '/CN=localhost' -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1'
fi
