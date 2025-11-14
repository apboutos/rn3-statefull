# Reportnet 3 - Local Setup

## Prerequisites

### Windows
- Docker + Docker Compose ([link](https://www.docker.com/))
- Disable path length limits:
  - Windows: [instructions](https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/The-Windows-10-default-path-length-limitation-MAX-PATH-is-256-characters.html)
  - Git: run as **admin**:
    ```bash
    git config --system core.longpaths true
    ```

### Linux / macOS
- Docker + Docker Compose

---

## Setup

### 1. Clone the repositories

```bash
# Clone eea.reportnet3
git clone https://github.com/eea/eea.reportnet3.git
cd eea.reportnet3
git checkout MasterOneVersion
cd ..
```

> *IMPORTANT NOTE*: after cloning eea.reportnet3 go to `eea.reportnet3\database\src\main\resources\db\migration\V75__Create_new_function_for_insert_geometry.sql` file and comment it. We have to run this script at database `datasets` manually.

### 2. Convert line endings (LF only!)

Run this inside **each cloned repo**:

```bash
git config core.autocrlf false
git rm --cached -r .
git reset --hard
```

---

## Run the stack

```bash
docker compose up -d
```

Wait until all services are up (Keycloak takes the longest).
Check Keycloak at [http://127.0.0.1:8083](http://127.0.0.1:8083) — once it loads, continue.

---

## Initialization

Go to [http://127.0.0.1:5001](http://127.0.0.1:5001):

- Click "Configurations"
- Fill in:
  - Import/Export paths (they can be the same)
  - Reportnet realm admin username and password
  - Optional: upload Consul config file
- Click **Do it**

Then:

- Go to [Keycloak](http://127.0.0.1:8083)
- Log in
- Go to `Reportnet` realm → `Clients` → `Reportnet`
- Enable **Authorization** and Save

---

## Dremio setup
For dremio we need to make some manual steps
Refer to [this file](services/dremio/README.md)

## If databases are not created

Run the following inside the running containers:

```bash
cd /docker-entrypoint-initdb.d
sed -i 's/\r$//' init_db.sh
sh init_db.sh
```

Repeat this in both:
- `crunchy-postgres`
- `orchestrator-postgres`

---

## Front-End Setup (Optional)

Install Node v14.21.3 from [this link](https://nodejs.org/download/release/v14.21.3/) (use `.msi` for Windows).

After installing:

```bash
node -v       # v14.21.3
npm -v        # 6.14.18
```

---

## Running & Stopping

Start the stack:

```bash
docker compose up -d
```

Stop it:

```bash
docker compose down
```
