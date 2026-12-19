FROM alpine:3.21 AS build
RUN apk add --no-cache build-base
COPY delayproxy.c /src/
RUN gcc -O2 -Wall -o /delayproxy /src/delayproxy.c
FROM alpine:3.21
COPY --from=build /delayproxy /usr/local/bin/delayproxy
CMD ["delayproxy"]