FROM public.ecr.aws/docker/library/alpine:3.21.2

RUN apk add --no-cache bash curl jq

WORKDIR /app

COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

ENTRYPOINT ["/app/entrypoint.sh"]
