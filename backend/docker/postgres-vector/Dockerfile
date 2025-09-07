FROM postgres:15-alpine

# Install build dependencies
RUN apk add --no-cache git build-base postgresql-dev

# Clone and build pgvector
RUN cd /tmp && \
    git clone --branch v0.5.1 https://github.com/pgvector/pgvector.git && \
    cd pgvector && \
    make && \
    make install && \
    cd / && \
    rm -rf /tmp/pgvector

# Clean up build dependencies
RUN apk del git build-base postgresql-dev