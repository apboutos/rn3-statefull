#!/bin/bash

set -euo pipefail

echo "================ STARTING DB INIT SCRIPT ================"

# Ensure directories exist
mkdir -p /var/lib/postgresql/migrated
mkdir -p /var/lib/postgresql/migrated/metabase

echo "----------------- 1: INIT METABASE DB -----------------"

if [ ! -f /var/lib/postgresql/migrated/init_metabase.sql ]; then
    echo "Creating Metabase database and roles..."
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --no-password <<- 'EOSQL'
        CREATE DATABASE metabase;
        CREATE ROLE testuser;
        CREATE ROLE dataflow;
        CREATE ROLE dataset;
        CREATE ROLE validation;
        CREATE ROLE recordstore;
EOSQL
    touch /var/lib/postgresql/migrated/init_metabase.sql
    echo "✅ Metabase initialized."
else
    echo "⏩ Metabase already initialized. Skipping."
fi

echo "----------------- 2: INIT DATASETS DB -----------------"

if [ ! -f /var/lib/postgresql/migrated/init_datasets.txt ]; then
    echo "Creating Datasets database and extensions..."
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --no-password <<- 'EOSQL'
        CREATE DATABASE datasets;
        \c datasets;
        CREATE EXTENSION postgis;
        CREATE EXTENSION postgis_topology;
        CREATE EXTENSION fuzzystrmatch;
        CREATE EXTENSION postgis_tiger_geocoder;
EOSQL
    touch /var/lib/postgresql/migrated/init_datasets.txt
    echo "✅ Datasets initialized."
else
    echo "⏩ Datasets already initialized. Skipping."
fi

echo "----------------- 3: APPLY METABASE MIGRATIONS -----------------"

found_files=false
while IFS= read -r incoming_file; do
    existing_file="/var/lib/postgresql/migrated/metabase/${incoming_file##*/}"
    if [ ! -f "$existing_file" ]; then
        echo "📄 Applying migration: $(basename "$incoming_file")"
        psql --username "$POSTGRES_USER" -d metabase -v ON_ERROR_STOP=1 -f "$incoming_file"
        cp "$incoming_file" "$existing_file"
        found_files=true
    else
        echo "✔️ Already applied: $(basename "$incoming_file")"
    fi
done < <(find /migration/metabase/incoming -name "*.sql" | sort -V)

if [ "$found_files" = false ]; then
    echo "ℹ️ No new Metabase migrations to apply."
fi

echo "----------------- 4: INSERT METABASE STARTER ENTRIES -----------------"

if [ ! -f /var/lib/postgresql/migrated/metabase_starter_entries.sql ]; then
    echo "Inserting default Metabase entries..."
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --no-password -d metabase <<- 'EOSQL'
        INSERT INTO public.data_provider_group(id, "name", "type") VALUES (2, 'All countries: EEA member countries PLUS other countries and territories', 'COUNTRY');
        INSERT INTO public.data_provider(id, "label", code, group_id) VALUES (2, 'Austria', 'AT', 2);
        INSERT INTO public.data_provider(id, "label", code, group_id) VALUES (7, 'Bulgaria', 'BG', 2);
EOSQL
    touch /var/lib/postgresql/migrated/metabase_starter_entries.sql
    echo "✅ Starter entries inserted."
else
    echo "⏩ Starter entries already present. Skipping."
fi

echo "----------------- 5: APPLY DATASET INIT COMMANDS -----------------"

datasets_file="/var/lib/postgresql/migrated/datasets_commands.sql"
if [ ! -f "$datasets_file" ]; then
    echo "Building dataset init SQL file from template..."
    tmp_file="/var/lib/postgresql/migrated/tmp.txt"
    sed "s/%dataset_name%/$DATASET_NAME/g" /docker-entrypoint-initdb.d/datasetInitCommands.txt > "$tmp_file"
    sed "s/%user%/$POSTGRES_USER/g" "$tmp_file" > "$datasets_file"
    rm "$tmp_file"

    echo "📄 Applying dataset initialization commands..."
    psql --username "$POSTGRES_USER" -d datasets -v ON_ERROR_STOP=1 -f "$datasets_file"
    echo "✅ Dataset init commands applied."
else
    echo "⏩ Dataset init commands already applied. Skipping."
fi

echo "================ DB INIT SCRIPT FINISHED ================"
