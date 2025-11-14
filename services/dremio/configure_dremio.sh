#!/bin/sh
# This script applies Dremio configurations via the REST API.

set -x

# --- Configuration ---
# IMPORTANT: Fill this with the credentials you create MANUALLY in the UI.
DREMIO_USER="admin"
DREMIO_PASSWORD='admin1234!' # <-- CHANGE THIS
DREMIO_URL="http://dremio:9047"

# --- STEP 1: Authenticate ---
echo "--> Authenticating as '$DREMIO_USER'..."
TOKEN=$(curl -s -X POST "$DREMIO_URL/apiv2/login" \
  -H "Content-Type: application/json" \
  -d "{\"userName\": \"$DREMIO_USER\", \"password\": \"$DREMIO_PASSWORD\"}" | jq -r '.token')

if [ -z "$TOKEN" ] || [ "$TOKEN" = "null" ]; then
    echo "--> FATAL: Authentication failed. Check credentials in the script."
    exit 1
fi
AUTH_HEADER="Authorization: _dremio$TOKEN"
echo "--> Authentication successful."

# --- STEP 2: Create first source (PARQUET) ---
echo "--> Creating S3 source: rn3-dataset"
curl -s -X POST "$DREMIO_URL/api/v3/source" \
  -H "$AUTH_HEADER" -H "Content-Type: application/json" \
  --data '{
      "name": "rn3-dataset", "type": "S3",
      "config": { "credentialType": "NONE", "secure": false,
        "externalBucketList": ["rn3-dataset"],
        "propertyList": [
          { "name": "fs.s3a.path.style.access", "value": "true" },
          { "name": "fs.s3a.endpoint", "value": "minio:9000" }
        ], "defaultCtasFormat": "PARQUET"
      }
  }'

# --- STEP 3: Create second source (ICEBERG) ---
echo "--> Creating S3 source: rn3-dataset-iceberg"
curl -s -X POST "$DREMIO_URL/api/v3/source" \
  -H "$AUTH_HEADER" -H "Content-Type: application/json" \
  --data '{
      "name": "rn3-dataset-iceberg", "type": "S3",
      "config": { "credentialType": "NONE", "secure": false,
        "externalBucketList": ["rn3-dataset-iceberg"],
        "propertyList": [
          { "name": "fs.s3a.path.style.access", "value": "true" },
          { "name": "fs.s3a.endpoint", "value": "minio:9000" }
        ], "defaultCtasFormat": "ICEBERG"
      }
  }'

# Note: The 'limits.single_field_size_bytes' setting API endpoint remains undiscovered.
# This setting will need to be configured manually in the UI for now.
echo "--> Manual Step Reminder: Set 'limits.single_field_size_bytes' in the UI."

echo ""
echo "--> Dremio source configuration complete!"