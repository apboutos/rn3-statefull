FROM postgis/postgis

# Copy SQL initialization scripts into the container
COPY scripts/init_db.sh /docker-entrypoint-initdb.d/init_db.sh

# Set permissions for initialization script
RUN chmod +x /docker-entrypoint-initdb.d/init_db.sh