#!/bin/sh
set -e

# Wait for MinIO to be ready
until mc alias set localminio http://minio:9000 admin password; do
    echo "Waiting for MinIO..."
    sleep 2
done

echo "✅ MinIO is up."

# Create buckets
mc mb localminio/rn3-dataset --ignore-existing
mc mb localminio/rn3-dataset-iceberg --ignore-existing
echo "✅ Buckets created."

# Set public (read/write) anonymous access policy
# FIX: Changed permission from 'download' to 'public' for write access
mc anonymous set public localminio/rn3-dataset
mc anonymous set public localminio/rn3-dataset-iceberg
echo "✅ Bucket policies set to public (read/write)."

# --- VERIFICATION ---
echo "\nVerifying policies..."
echo "Policy for rn3-dataset:"
mc policy get localminio/rn3-dataset

echo "\nPolicy for rn3-dataset-iceberg:"
mc policy get localminio/rn3-dataset-iceberg

echo "\n✅ MinIO setup complete."