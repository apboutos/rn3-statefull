# Use the specific 24.1.0 official Dremio image as the base
FROM dremio/dremio-oss:24.1.0

# Switch to the root user to install packages
USER root
RUN apt-get update && apt-get install -y curl jq
# Switch back to the dremio user
USER dremio

# Copy the GIS plugin JAR
COPY --chown=dremio:dremio dremio-udf-gis-0.12.0.jar /opt/dremio/jars/3rdparty/

# Copy the configuration script and make it executable
COPY --chown=dremio:dremio configure_dremio.sh /opt/dremio/
RUN chmod +x /opt/dremio/configure_dremio.sh