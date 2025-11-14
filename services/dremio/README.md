# Dremio Manual Setup ⚙️

This guide covers the one-time manual steps required to configure the Dremio service after its initial startup.

---

## Prerequisites

First, ensure all services are up and running by executing:

```sh
docker compose up -d --build
```

---

## Step 1: Create the Dremio Administrator

1. Open your web browser and navigate to `http://localhost:9047`.
2. You will be prompted to register. Complete the form to create your initial **admin** user.
3. **Remember the password you choose**, as you will need it in the next step. Password proposed: `admin1234!`

---

## Step 2: Update the Configuration Script

> Skip **Step 2** if your password is already `admin1234!`

1. Open the script file located at: `services/dremio/configure_dremio.sh`.
2. Update the `DREMIO_PASSWORD` variable with the password you created in the previous step.

```bash
# ...
DREMIO_PASSWORD='your_manual_password' # <-- CHANGE THIS
# ...
```
3. Save the file.

---

## Step 3: Run the Configuration Script

This script will automatically connect Dremio to the MinIO data sources.

> Skip step 1 and 2 if your password is `admin1234!`. Step 1 and 2 are only there to upload the updated file.

1. **Rebuild the Dremio image** to include your updated password:

```sh
docker compose build --no-cache dremio
```
2. **Restart the Dremio service**:

```sh
docker compose up -d --force-recreate dremio
```
3. **Run the configuration script**:

```sh
docker exec dremio /opt/dremio/configure_dremio.sh
```
---

## Step 4: Manually Set Support Key

The final step is to set one configuration value in the Dremio UI.

1. Log in to the **Dremio UI**.
2. Navigate to **Settings** (the gear icon ⚙️ in the bottom-left corner).
3. Select the **Support** tab.
4. Find the key `limits.single_field_size_bytes` and set its value to **69914560**.

Your Dremio setup is now complete. 🎉

---



### 🧪 Dremio MinIO Setup – Create S3 Sources via API

1. **Get your Dremio API token**
    ```bash
    TOKEN=$(curl -s -X POST http://localhost:9047/apiv2/login \
        -H "Content-Type: application/json" \
        -d '{"userName": "dremio", "password": "dremio"}' | jq -r '.token')
    ```

2. **Create first source (PARQUET)**

    ```bash
    curl -s -X POST http://localhost:9047/api/v3/source \
    -H "Authorization: _dremio$TOKEN" \
    -H "Content-Type: application/json" \
    --data '{
        "name": "rn3-dataset",
        "type": "S3",
        "config": {
        "credentialType": "NONE",
        "secure": false,
        "externalBucketList": ["rn3-dataset"],
        "propertyList": [
            { "name": "fs.s3a.path.style.access", "value": "true" },
            { "name": "fs.s3a.endpoint", "value": "minio:9002" }
        ],
        "defaultCtasFormat": "PARQUET"
        }
    }'

    ```

3. **Create second source (ICEBERG)**

    ```bash
    curl -s -X POST http://localhost:9047/api/v3/source \
    -H "Authorization: _dremio$TOKEN" \
    -H "Content-Type: application/json" \
    --data '{
        "name": "rn3-dataset-iceberg",
        "type": "S3",
        "config": {
        "credentialType": "NONE",
        "secure": false,
        "externalBucketList": ["rn3-dataset-iceberg"],
        "propertyList": [
            { "name": "fs.s3a.path.style.access", "value": "true" },
            { "name": "fs.s3a.endpoint", "value": "minio:9002" }
        ],
        "defaultCtasFormat": "ICEBERG"
        }
    }'
    ```

### 🐪 Dremio final steps

After creating your S3 data sources (`rn3-dataset` and `rn3-dataset-iceberg`), you need to adjust a few settings for each one.

#### Enable Compatibility Mode (for MinIO)

This step is crucial for connecting Dremio to a non-AWS S3-compatible object store like MinIO.

1. In the Dremio UI, right click your S3 source and select 'Settings'
2. Select the **Advanced Options** tab.
3. Check the box for **Enable compatibility mode**.
> Both sources should have compatibility mode turned on

#### Configure Reflection Refresh and Expiration

These settings control how often Dremio updates its data reflections (accelerator structures).

1. While still in the source settings, select the **Reflection Refresh** tab.
2. For **Full Refresh**, set "Refresh every" to **1 hour**.
3. For **Incremental Refresh**, also set "Refresh every" to **1 hour**.
4. For both refresh types, check the box for **Never expire**.
* **Note**: Setting a refresh interval but also having the data never expire might seem counterintuitive and could be a UI bug, but it is the required configuration for this setup.
5. Click **Save** to apply the changes.

Dremio is ready!