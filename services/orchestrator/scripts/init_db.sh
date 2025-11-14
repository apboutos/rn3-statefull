#!/bin/bash

echo "----------------- 1 -----------------"
mkdir -p /var/lib/postgresql/migrated
mkdir -p /var/lib/postgresql/migrated/orchestrator

echo "----------------- 2 -----------------"
# Check if the orchestrator_db database is initialized.
if [ ! -f /var/lib/postgresql/migrated/init_orchestrator.sql ]; then
    # Run the commands that initialize the orchestrator_db database.
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --no-password <<- 'EOSQL'
        CREATE DATABASE orchestrator_db;
EOSQL
    # Wait until orchestrator_db becomes available
    until psql --username "$POSTGRES_USER" -lqt | cut -d \| -f 1 | grep -qw orchestrator_db; do
        echo "Waiting for orchestrator_db to be ready..."
        sleep 1
    done
    # Create a file to signify that the database is initialized.
    touch /var/lib/postgresql/migrated/init_orchestrator.sql
fi

echo "----------------- 3 -----------------"
# Loop over the incoming sql files sorted by their number...
for incoming_file in `find /migration/orchestrator/incoming -name "*.sql" | sort -V`
do
    # Create the file path of the already migrated file.
    existing_file=/var/lib/postgresql/migrated/orchestrator/${incoming_file##*/}

    # If the migrated file does not exist...
    if [ ! -f $existing_file ]; then
        echo "file: $incoming_file"
        # Run the sql script.
        psql --username "$POSTGRES_USER" -d orchestrator_db -f $incoming_file
        # Move it to the migrated folder.
        cp $incoming_file $existing_file
    fi
done
