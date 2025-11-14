import json
from typing import Awaitable, Optional, Sequence
import asyncio
import base64
from itertools import batched
from functools import wraps
from collections import defaultdict
import re

import httpx
from httpx import AsyncClient
from attrs import define, field

from . import (
    CONSUL_CONTAINER,
    CONSUL_INIT_PATH,
    KEYCLOAK_CONTAINER,
    KEYCLOAK_ADMIN_UN,
    KEYCLOAK_ADMIN_PW,
    KEYCLOAK_MASTER_REALM,
    KEYCLOAK_REPORTNET_ROLE,
    KEYCLOAK_REPORTNET_UN,
    KEYCLOAK_REPORTNET_PW,
)
from .debug_tools import debug_msg, debug_pp


re_detect_variable_from_path = re.compile(r"^\$\{(\w+):.*$")
consul_import_paths = {
    'config/dataset/importPath': 'DATASET_PATH',
    'config/dataset/importStorePath': 'IMPORT_STORE_PATH',
    'config/dataset/pathPublicFile': 'DATASET_PUBLIC_FILE_PATH',
    'config/recordstore/pathSnapshot': 'SNAPSHOT_PATH',
    'config/recordstore/pathSnapshotDisabled': 'SNAPSHOT_DISABLED_PATH',
    'config/ums/umsExportPathFile': 'UMS_EXPORT_FILES_PATH',
    'config/dataflow/exportDataflowSchemaInformationPath': 'DATAFLOW_EXPORT_SCHEMA_INFORMATION_PATH',
    'config/validation/validationExportPathFile': 'VALIDATION_EXPORT_FILES_PATH',

    'config/application/importPath': 'DATASET_PATH',

}
consul_export_paths = {
    'config/application/exportDLPath': None,
    'config/application/parquet.file.path': None,
    'config/dataset/exportPath': 'DATASET_EXPORT_PATH',
    'config/dataset/exportDLPath': None,
}

consul_checks = {
    'config/application/spring.redis.host': '${REDIS_HOST:127.0.0.1}', # ToDo: create endpoint to set to 172.17.0.somthing
    'config/application/spring.redis.port': '${REDIS_PORT:6379}',
    'config/indexsearch/management.health.elasticsearch.enabled': 'false',
    
    "config/orchestrator/feign.client.config.default.connectTimeout": "${FEIGN_CLIENT_READ_TIMEOUT:10000}",
    "config/orchestrator/feign.client.config.default.loggerLevel": "${FEIGN_CLIENT_LOG_LEVEL:basic}",
    "config/orchestrator/feign.client.config.default.readTimeout": "${FEIGN_CLIENT_READ_TIMEOUT:10000}",
    "config/orchestrator/kafka.bootstrapAddress": "${KAFKA_BOOTSTRAP_URL:localhost:9092}",
    "config/orchestrator/management.endpoint.health.show-details": "always",
    "config/orchestrator/management.endpoints.web.exposure.include": "*",
    "config/orchestrator/management.metrics.export.elastic.enabled": "${ELASTIC_METRIC_ENABLE:false}",
    "config/orchestrator/management.metrics.export.elastic.host": "${ELASTIC_HOST:https://elasticmetrics.eea.europa.eu:443}",
    "config/orchestrator/management.metrics.export.elastic.index": "${ELASTIC_INDEX:dev-ums-metrics}",
    "config/orchestrator/management.metrics.export.elastic.indexDateFormat": "${ELASTIC_INDEX_DATE_FORMAT:yyyy-MM}",
    "config/orchestrator/management.metrics.export.elastic.password": "${ELASTIC_PASSWORD:Wh1teTea70}",
    "config/orchestrator/management.metrics.export.elastic.userName": "${ELASTIC_USERNAME:admin}",
    "config/orchestrator/scheduling.inProgress.copyToEUDataset.maximum.jobs": "${IN_PROGRESS_COPY_TO_EU_DATASET_MAXIMUM_JOBS:2}",
    "config/orchestrator/scheduling.inProgress.export.maximum.jobs": "${IN_PROGRESS_EXPORT_MAXIMUM_JOBS:2}",
    "config/orchestrator/scheduling.inProgress.import.maximum.jobs": "${IN_PROGRESS_IMPORT_MAXIMUM_JOBS:2}",
    "config/orchestrator/scheduling.inProgress.release.maximum.jobs": "${IN_PROGRESS_RELEASE_MAXIMUM_JOBS:2}",
    "config/orchestrator/scheduling.inProgress.release.task.max.time": "60",
    "config/orchestrator/scheduling.inProgress.validation.maximum.jobs": "${IN_PROGRESS_VALIDATION_MAXIMUM_JOBS:2}",
    "config/orchestrator/scheduling.inProgress.validation.process.without.task.max.time": "60",
    "config/orchestrator/scheduling.inProgress.validation.task.max.time": "${IN_PROGRESS_TASK_MAX_TIME:60}",
    "config/orchestrator/spring.jpa.hibernate.ddl-auto": "${ORCHESTRATOR_DDL_AUTO:update}",
    "config/orchestrator/spring.jpa.hibernate.flushMode": "${ORCHESTRATOR_FLUSH_MODE:commit}",
    "config/orchestrator/spring.jpa.hibernate.show-sql": "${ORCHESTRATOR_SHOW_SQL:false}",
    "config/orchestrator/spring.jpa.properties.hibernate.dialect": "${ORCHESTRATOR_HIBERNATE_DIALECT:org.hibernate.dialect.PostgreSQLDialect}",
    "config/orchestrator/scheduling.inProgress.import.task.max.ms.restart": "7200000",
    "config/orchestrator/scheduling.inProgress.import.task.max.ms.fail": "7200000",
    "config/orchestrator/scheduling.inProgress.import.jobs.without.tasks.max.time": "7200000",
    "config/orchestrator/scheduling.inProgress.job.without.process.max.time": "${IN_PROGRESS_JOB_WITHOUT_PROCESS_MAX_TIME:10}",
    "config/orchestrator/scheduling.inProgress.fme.import.jobs.without.tasks.max.time": "18000000",
    "config/orchestrator/scheduling.inProgress.validation.job.finished.task.max.time": "${IN_PROGRESS_VALIDATION_JOB_FINISHED_TASK_MAX_TIME:30}",
    "config/orchestrator/scheduling.inProgress.import.job.completed.task.max.time": "${IN_PROGRESS_IMPORT_JOB_FINISHED_TASK_MAX_TIME:30}",
    "config/orchestrator/integration.fme.polling.token": "${FME_POLLING_TOKEN:Basic UmVwb3J0bmV0MzpSZXBvcnRuZXQzXzIwMjAh}",
    "config/orchestrator/scheduling.inProgress.import.fme.jobs.without.callback.max.time": "1800000",
    "config/orchestrator/scheduling.inQueue.process.inProgress.job.max.ms": "300000",
    
    "config/application/spring.datasource.orchestratorDb.driver-class-name": "${ORCHESTRATOR_DRIVER_CLASS:org.postgresql.Driver}",
    "config/application/spring.datasource.orchestratorDb.password": "${ORCHESTRATOR_CONNECTION_PASSWORD:root}",
    "config/application/spring.datasource.orchestratorDb.url": "${ORCHESTRATOR_CONNECTION_URL:jdbc:postgresql://localhost:5431/orchestrator_db}",
    "config/application/spring.datasource.orchestratorDb.username": "${ORCHESTRATOR_CONNECTION_USER:root}",
    "config/application/spring.jpa.hibernate.orchestratorDb.ddl-auto": "${ORCHESTRATOR_DDL_AUTO:validate}",

    "config/dataset/spring.datasource.driverClassName": "${DATASET_DRIVER_CLASS:org.postgresql.Driver}",
    "config/dataset/spring.datasource.url": "${DATASET_CONNECTION_STRING:jdbc:postgresql://localhost/datasets}",

}


def b64_to_utf8(p: str) -> str:
    return base64.b64decode(p).decode('utf-8')


def utf8_to_b64(p: str) -> str:
    return base64.b64encode(p.encode('utf-8')).decode('utf-8')


class ConsulKeycloak:
    
    def __init__(self,):
        self.public_key = None
        self.secret = None
        self.redirect_uri = "http://localhost:3000/data-flow-task/"
        self.admin_un = None
        self.admin_pw = None
        pass
    
    @property
    def mapping(self,):
        return {
            "config/application/eea.keycloak.publicKey": f"${{KEYCLOAK_CLIENT_PUBLIC_KEY:{self.public_key}}}",
            "config/application/eea.keycloak.secret": f"${{KEYCLOAK_SECRET:{self.secret}}}",
            "config/application/eea.keycloak.redirect_uri": f"${{KEYCLOAK_REDIRECT_URI:{self.redirect_uri}}}",
            "config/ums/eea.keycloak.admin.user": f"${{KEYCLOAK_ADMIN_USER:{self.admin_un}}}",
            "config/ums/eea.keycloak.admin.password": f"${{KEYCLOAK_ADMIN_PASSWORD:{self.admin_pw}}}",
            "config/application/eea.keycloak.admin.user": f"${{KEYCLOAK_ADMIN_USER:{self.admin_un}}}",
            "config/application/eea.keycloak.admin.password": f"${{KEYCLOAK_ADMIN_PASSWORD:{self.admin_pw}}}",
        }

    pass


class Configurator:
    
    def __init__(self, import_path=None, export_path=None, rn_username=None, rn_password=None,
                 consul_init=True, update_user_if_exists=True):
        self.import_path = import_path
        self.export_path = export_path

        self.consul_init = consul_init
        self.update_user_if_exists = update_user_if_exists
        self.consul_json = None

        # Keycloak
        self.kc_token = None

        # Realm information
        self.kc_realm = 'Reportnet'

        # Admin credentials
        self.kc_host = f'{KEYCLOAK_CONTAINER}/auth'
        self.kc_admin_username = KEYCLOAK_ADMIN_UN
        self.kc_admin_password = KEYCLOAK_ADMIN_PW
        self.kc_master_realm = KEYCLOAK_MASTER_REALM
        
        self.consul_keycloak = ConsulKeycloak()
        self.consul_keycloak.admin_un = rn_username if rn_username is not None else KEYCLOAK_REPORTNET_UN
        self.consul_keycloak.admin_pw = rn_password if rn_password is not None else KEYCLOAK_REPORTNET_PW
        pass

    @property
    def kc_rn_username(self) -> str:
        return self.consul_keycloak.admin_un

    @property
    def kc_rn_password(self) -> str:
        return self.consul_keycloak.admin_pw

    @kc_rn_username.setter
    def kc_rn_username(self, username: str):
        self.consul_keycloak.admin_un = username

    @kc_rn_password.setter
    def kc_rn_password(self, password: str):
        self.consul_keycloak.admin_pw = password

    async def do_work(self,):
        await self._do_work()
        return True

    async def add_user(self, username: str, password: str, roles: Optional[Sequence[str]] = None):

        timeout = httpx.Timeout(5.0, pool=5.0)
        limits = httpx.Limits(max_connections=None, max_keepalive_connections=0)
        client = httpx.AsyncClient(timeout=timeout, limits=limits)
        async with client:
            user_id = await self._keycloak_add_user(client, username, password)
            await self._keycloak_assign_realm_role(client, user_id, roles)

    async def _do_work(self):

        timeout = httpx.Timeout(5.0, pool=5.0)
        limits = httpx.Limits(max_connections=None, max_keepalive_connections=0)
        client = httpx.AsyncClient(timeout=timeout, limits=limits)
        async with client:

            if self.consul_init:
                await self._consul_init(client)
            await self._keycloak_public_key(client)
            await self._keycloak_client_secret(client)
            await self._keycloak_client_settings(client)
            await self._keycloak_role_and_user(client)
            await self._consul_paths(client)
            await self._consul_other(client)
            
        return

    @staticmethod
    def add_dependencies(*dependencies: callable):
        def decorator(func):
            if 'dependencies' in func.__dict__:
                func.dependencies.update(dependencies)
            else:
                func.dependencies = {*dependencies}

            @wraps(func)
            def wrapper(self, *args, **kwargs):
                value = func(self, *args, **kwargs)
                return value

            return wrapper

        return decorator

    async def _execute_functions(self, funcs: Sequence[callable]):
        dependencies = dict()
        dependants = defaultdict(list)
        for f in funcs:
            if 'dependencies' not in f.__dict__:
                f.dependencies = set()
            deps = f.dependencies
            dependencies[f.__name__] = [*deps]
            for dep in deps:
                dependants[dep.__name__] = f.__name__
            pass

        return

    async def _consul_init(self, client: AsyncClient):
        url = f"http://consul:8500/v1/txn"
        n = 64
        
        if self.consul_json is not None:
            data = self.consul_json
        else:
            with open(CONSUL_INIT_PATH) as fh:
                data = json.load(fh)

        batched_data = [
            [
                {
                    'KV': {
                        'Verb': 'set',
                        'Key': x['key'],
                        'Flags': x['flags'] if 'flags' in x else 0,
                        'Value': x['value'],
                    }
                } for x in batch
            ] for batch in batched(data, n)
        ]

        awaitables = [client.put(url, json=batch) for batch in batched_data]

        results = await asyncio.gather(*awaitables)

        has_errors = False
        for result in results:
            if result.status_code not in {200, 201}:
                has_errors = True
                debug_msg(f'Error: {result}')

        return has_errors

    async def _keycloak_public_key(self, client: AsyncClient):
        keys_url = f'{self.kc_host}/admin/realms/{self.kc_realm}/keys'

        response1 = await self._keycloak_wrapper(client, "GET", keys_url)
        if response1.status_code != 200:
            debug_msg(f'Error: {response1}')
            return False

        for key in response1.json()['keys']:
            if key['type'] != 'RSA':
                continue

            rsa_public_key = key['publicKey']
            # debug_msg(f"SUCCESS!!!")
            # debug_msg(rsa_public_key)
            break
        else:
            debug_msg(f'Error: No key returned in response.')
            return False

        self.consul_keycloak.public_key = rsa_public_key

        return True

    async def _keycloak_client_secret(self, client: AsyncClient):
        client_name = 'reportnet'
        url_prefix = f'{self.kc_host}/admin/realms/{self.kc_realm}/clients'
        client_url = f'{url_prefix}?clientId={client_name}'

        # Get client id
        response1 = await self._keycloak_wrapper(client, "GET", client_url)
        if response1.status_code != 200:
            debug_msg(f'Error: {response1}')
            return

        client_id = response1.json()[0]['id']

        # Get client secret
        secret_url = f'{url_prefix}/{client_id}/client-secret'
        response2 = await self._keycloak_wrapper(client, "GET", secret_url)
        if response2.status_code != 200:
            debug_msg(f'Error: {response2}')
            return

        client_secret = response2.json()['value']

        if "*" in client_secret:
            debug_msg("------------------ Not generated, generating... ------------------")

            response3 = await self._keycloak_wrapper(client, "POST", secret_url)
            if response3.status_code != 200:
                debug_msg(f'Error: {response3}')
                return

            client_secret = response3.json()['value']
            pass

        self.consul_keycloak.secret = client_secret

        return

    async def _keycloak_client_settings(self, client: AsyncClient):
        client_name = 'reportnet'

        url_prefix = f'{self.kc_host}/admin/realms/{self.kc_realm}/clients'
        url_get_client = f'{url_prefix}?clientId={client_name}'

        response1 = await self._keycloak_wrapper(client, "GET", url_get_client)

        if response1.status_code != 200:
            debug_msg(f'Error: {response1}')
            return False

        client_id = response1.json()[0]['id']

        url_put_client = f'{url_prefix}/{client_id}'
        redirect_uirs = ['/']
        client_data = {
            'clientId': client_name,
            'redirectUris': redirect_uirs,
            # 'authorizationServicesEnabled': True,
        }
        response2 = await self._keycloak_wrapper(client, "PUT", url_put_client, data=client_data)
        if response2.status_code not in {200, 201, 204}:
            debug_msg(f'Error: {response2}')
            return False

        return True

    async def _keycloak_role_and_user(self, client: AsyncClient):
        role_name = KEYCLOAK_REPORTNET_ROLE
        user_username = self.consul_keycloak.admin_un
        user_password = self.consul_keycloak.admin_pw

        url_prefix = f'{self.kc_host}/admin/realms/{self.kc_realm}'
        url_role_prefix = f'{url_prefix}/roles'

        # Create role

        role_data = {
            'name': role_name
        }

        # Get roles
        url_roles = url_role_prefix
        response1 = await self._keycloak_wrapper(client, "GET", url_roles)
        role_name2id = {x['name']: x['id'] for x in response1.json()}

        # Check if the role we want to create exists
        role_id = role_name2id.get(role_name)

        # Create role if it doesn't exist
        if role_id is None:
            response2 = await self._keycloak_wrapper(client, "POST", url_roles, data=role_data)

        # Create user and assign roles to it

        user_id = await self._keycloak_add_user(client, user_username, user_password)
        await self._keycloak_assign_realm_role(client, user_id)
        return

    async def _keycloak_role_and_user_old(self, client: AsyncClient):
        role_name = KEYCLOAK_REPORTNET_ROLE
        user_username = self.consul_keycloak.admin_un
        user_password = self.consul_keycloak.admin_pw

        client_role = 'realm-management'

        url_prefix = f'{self.kc_host}/admin/realms/{self.kc_realm}'
        url_role_prefix = f'{url_prefix}/roles'
        url_user_prefix = f'{url_prefix}/users'
        url_client_prefix = f'{url_prefix}/clients'

        # =============================== STEP 1: Create role =============================== #
        if True:
            role_data = {
                'name': role_name
            }

            # Get roles
            url_roles = url_role_prefix
            response1 = await self._keycloak_wrapper(client, "GET", url_roles)
            role_name2id = {x['name']: x['id'] for x in response1.json()}

            # Check if the role we want to create exists
            role_id = role_name2id.get(role_name)

            # Create or update role
            if role_id is None:
                response2 = await self._keycloak_wrapper(client, "POST", url_roles, data=role_data)

        # =============================== STEP 2: Create user =============================== #
        if True:
            user_data = {
                'username': user_username,
                'enabled': True,
                'credentials': [{
                    'type': 'password',
                    'value': user_password,
                    'temporary': False,
                }],
            }

            # Get users
            url_users = f'{url_user_prefix}'
            response3 = await self._keycloak_wrapper(client, "GET", url_users)
            users_username2id = {x['username']: x['id'] for x in response3.json()}

            # Check if the user we want to create exists
            user_id = users_username2id.get(user_username)

            # Create or update user
            if user_id is None:
                response4 = await self._keycloak_wrapper(client, "POST", url_users, data=user_data)
            elif self.update_user_if_exists:
                url_users_update = f'{url_user_prefix}/{user_id}'
                response5 = await self._keycloak_wrapper(client, "PUT", url_users_update, data=user_data)

            # Get user_id
            if user_id is None:
                url_users_user = f'{url_user_prefix}?username={user_username}'
                response6 = await self._keycloak_wrapper(client, "GET", url_users_user)
                user_id = response6.json()[0]['id']

        # =============================== STEP 3a: Assign realm level roles =============================== #
        if True:
            url_uroles_realm = f'{url_user_prefix}/{user_id}/role-mappings/realm'
            url_uroles_realm_avail = f'{url_uroles_realm}/available'

            # Find all available realm roles for the user_id and confirm the created role is in them
            response7 = await self._keycloak_wrapper(client, "GET", url_uroles_realm_avail)
            avail_realm_roles_name2id = {x['name']: x['id'] for x in response7.json()}
            if role_name not in avail_realm_roles_name2id:
                debug_msg(f'Role {role_name} not avaliable for user {user_username} ({user_id=})')

            # Assign all realm roles to the user
            realm_roles_to_add = [{
                'id': value,
                'name': key,
            } for key, value in avail_realm_roles_name2id.items()]

            if len(realm_roles_to_add) > 0:
                response8 = await self._keycloak_wrapper(client, "POST", url_uroles_realm,
                                                          data=realm_roles_to_add)

            # Check that the roles are all in the user
            response9 = await self._keycloak_wrapper(client, "GET", url_uroles_realm)
            realm_roles_not_added = set(avail_realm_roles_name2id.values()) - {x['id'] for x in response9.json()}

            # Check that there are no available realm roles
            response10 = await self._keycloak_wrapper(client, "GET", url_uroles_realm_avail)
            realm_roles_not_added.update({x['id'] for x in response10.json()})
            realm_roles_not_added = list(realm_roles_not_added)

            if len(realm_roles_not_added) > 0:
                debug_msg('Realm roles not added: ')
                for realm_role_id in realm_roles_not_added:
                    debug_msg(f'- {realm_role_id}')

        # =============================== STEP 3b: Assign user level roles =============================== #
        if True:
            url_clients = f'{url_client_prefix}'
            url_this_client = f'{url_clients}?clientId={client_role}'

            # Get the client id for the client realm management
            response11 = await self._keycloak_wrapper(client, "GET", url_this_client)
            client_id = response11.json()[0]['id']

            # Get all available client roles for the user

            url_croles_realm = f'{url_user_prefix}/{user_id}/role-mappings/clients/{client_id}'
            url_croles_realm_avail = f'{url_croles_realm}/available'

            response12 = await self._keycloak_wrapper(client, "GET", url_croles_realm_avail)
            avail_client_roles_name2id = {x['name']: x['id'] for x in response12.json()}

            # Assign all of them to the user
            client_roles_to_add = [{
                'id': v,
                'name': k,
            } for k, v in avail_client_roles_name2id.items()]
            if len(client_roles_to_add) > 0:
                response13 = await self._keycloak_wrapper(client, "POST", url_croles_realm,
                                                          data=client_roles_to_add)

            # Check that the role ids are all in the user
            response14 = await self._keycloak_wrapper(client, "GET", url_croles_realm)
            client_roles_not_added = set(avail_client_roles_name2id.values()) - {x['id'] for x in response14.json()}

            # Check that there are no available client roles
            response15 = await self._keycloak_wrapper(client, "GET", url_croles_realm_avail)
            client_roles_not_added.update({x['id'] for x in response15.json()})
            client_roles_not_added = list(client_roles_not_added)

            # Print all roles that are not assigned to the user

            if len(client_roles_not_added) > 0:
                debug_msg('Client roles not added: ')
                for client_role_id in client_roles_not_added:
                    debug_msg(f'- {client_role_id}')

        self.consul_keycloak.admin_un = user_username
        self.consul_keycloak.admin_pw = user_password
        return

    async def _keycloak_add_user(self, client: AsyncClient, username: str, password:str) -> str:

        url_prefix = f'{self.kc_host}/admin/realms/{self.kc_realm}'
        url_user_prefix = f'{url_prefix}/users'

        user_data = {
            'username': username,
            'email': f'{username}@eea.eu',
            'enabled': True,
            'credentials': [{
                'type': 'password',
                'value': password,
                'temporary': False,
            }],
        }

        # Get users
        url_users = f'{url_user_prefix}'
        response3 = await self._keycloak_wrapper(client, "GET", url_users)
        users_username2id = {x['username']: x['id'] for x in response3.json()}

        # Check if the user we want to create exists
        user_id = users_username2id.get(username)

        # Create or update user
        if user_id is None:
            response4 = await self._keycloak_wrapper(client, "POST", url_users, data=user_data)
        elif self.update_user_if_exists:
            url_users_update = f'{url_user_prefix}/{user_id}'
            response5 = await self._keycloak_wrapper(client, "PUT", url_users_update, data=user_data)

        # Get user_id
        if user_id is None:
            url_users_user = f'{url_user_prefix}?username={username}'
            response6 = await self._keycloak_wrapper(client, "GET", url_users_user)
            user_id = response6.json()[0]['id']

        # Get all group ids for the user
        url_users_groups = f'{url_user_prefix}/{user_id}/groups'
        response6 = await self._keycloak_wrapper(client, "GET", url_users_groups)

        tasks = [self._keycloak_wrapper(client, "DELETE", f'{url_users_groups}/{group['id']}')
                 for group in response6.json()]

        responses = await asyncio.gather(*tasks)

        return user_id

    async def _keycloak_assign_realm_role(self, client: AsyncClient, user_id: str,
                                          roles: Optional[Sequence[str]] = None):

        url_prefix = f'{self.kc_host}/admin/realms/{self.kc_realm}'
        url_user_prefix = f'{url_prefix}/users'
        url_uroles_realm = f'{url_user_prefix}/{user_id}/role-mappings/realm'
        url_uroles_realm_avail = f'{url_uroles_realm}/available'

        # Find all available realm roles for the user_id and confirm the created role is in them
        response7 = await self._keycloak_wrapper(client, "GET", url_uroles_realm_avail)
        avail_realm_roles_name2id = {x['name']: x['id'] for x in response7.json()}
        response8 = await self._keycloak_wrapper(client, "GET", url_uroles_realm)
        realm_roles_name2id = {x['name']: x['id'] for x in response8.json()}

        if roles is None:
            # Assign all realm roles to the user
            realm_roles_to_add = [{
                'id': value,
                'name': key,
            } for key, value in avail_realm_roles_name2id.items()]
        else:
            realm_roles_to_add = []
            for r_name, r_id in avail_realm_roles_name2id.items():
                for role in roles:
                    if role in r_name.lower():
                        realm_roles_to_add.append({
                            'id': r_id,
                            'name': r_name,
                        })

            if not realm_roles_to_add:
                for r_name in realm_roles_name2id:
                    for role in roles:
                        if role in r_name.lower():
                            return True
                return False

        if len(realm_roles_to_add) > 0:
            response9 = await self._keycloak_wrapper(client, "POST", url_uroles_realm,
                                                     data=realm_roles_to_add)
            if response9.status_code not in {200, 201, 204}:
                debug_msg(f"Error: {response9}")
        
        if roles is None or "admin" in roles:
            await self._keycloak_assign_all_client_roles(client, user_id)

        return True

    async def _keycloak_assign_all_client_roles(self, client: AsyncClient, user_id: str, client_name: str = None):
        if not client_name:
            client_name = 'realm-management'
        
        url_prefix = f'{self.kc_host}/admin/realms/{self.kc_realm}'
        url_user_prefix = f'{url_prefix}/users'
        url_client_prefix = f'{url_prefix}/clients'

        url_clients = f'{url_client_prefix}'
        url_this_client = f'{url_clients}?clientId={client_name}'

        # Get the client id for the client realm management
        response11 = await self._keycloak_wrapper(client, "GET", url_this_client)
        client_id = response11.json()[0]['id']

        # Get all available client roles for the user

        url_croles_realm = f'{url_user_prefix}/{user_id}/role-mappings/clients/{client_id}'
        url_croles_realm_avail = f'{url_croles_realm}/available'

        response12 = await self._keycloak_wrapper(client, "GET", url_croles_realm_avail)
        avail_client_roles_name2id = {x['name']: x['id'] for x in response12.json()}

        # Assign all of them to the user
        client_roles_to_add = [{
            'id': v,
            'name': k,
        } for k, v in avail_client_roles_name2id.items()]
        if len(client_roles_to_add) > 0:
            response13 = await self._keycloak_wrapper(client, "POST", url_croles_realm,
                                                      data=client_roles_to_add)

        return

    async def _keycloak_wrapper(self, client: AsyncClient, method: str, url: str, data=None):
        token_url = f'{self.kc_host}/realms/master/protocol/openid-connect/token'
        token_data = {
            'grant_type': 'password',
            'client_id': 'admin-cli',
            'username': self.kc_admin_username,
            'password': self.kc_admin_password,
        }
        if self.kc_token is None:
            response1 = await client.post(token_url, data=token_data)
            if response1.status_code != 200:
                debug_msg(f'Error: {response1}')
                return response1
            self.kc_token = response1.json()['access_token']

        headers = {
            'Authorization': f'Bearer {self.kc_token}',
            'Content-Type': 'application/json'
        }

        response2 = await client.request(method, url, headers=headers, json=data)
        if response2.status_code != 401:
            return response2

        response3 = await client.post(token_url, data=token_data)
        if response3.status_code != 200:
            debug_msg(f'Error: {response3}')
            return response3
        self.kc_token = response3.json()['access_token']

        headers = {
            'Authorization': f'Bearer {self.kc_token}',
            'Content-Type': 'application/json'
        }

        response4 = await client.request(method, url, headers=headers, json=data)
        return response4
    
    # @add_dependencies(_consul_init)
    async def _consul_paths(self, client: AsyncClient):
        task1 = self._consul_path_config(client, consul_import_paths, self.import_path)
        task2 = self._consul_path_config(client, consul_export_paths, self.export_path)

        res1, res2 = await asyncio.gather(task1, task2)

        return res1 and res2

    @staticmethod
    async def _consul_path_config(client: AsyncClient, consul_kv: dict[str, Optional[str]], dir_path: str) -> bool:
        _consul_paths = {**consul_kv}

        # Create request data
        url = f"{CONSUL_CONTAINER}/v1/txn"

        inherits_format = True

        if inherits_format:
            # Describe what consul keys' values to get
            get_payload = [{
                'KV': {
                    'Verb': 'get-or-empty',
                    'Key': p
                }
            } for p in _consul_paths.keys()]

            # Send request
            response1 = await client.put(url, json=get_payload)
            if response1.status_code != 200:
                debug_msg(f'Error: {response1}')
                return False

            results = response1.json()['Results']

            for result in results:
                if (info := result.get('KV')) is None:
                    debug_msg(f"Error: Expected key KV in consul response")
                    return False

                if info["Value"] is not None:
                    value = b64_to_utf8(info["Value"])

                    # Look for the variable name in the format of "${varname:path}"
                    if (m := re_detect_variable_from_path.match(value)) is not None:
                        # Save the variable name.
                        _consul_paths[info["Key"]] = m[1]
                    else:
                        # There is no variable name detected.
                        _consul_paths[info["Key"]] = None
            pass

        # Describe the keys and values that will be set. The value is a base64 encoded string that contains
        # either the path or the path in the form "${varname:path}".
        set_payload = [{
            'KV': {
                'Verb': 'set',
                'Key': p,
                'Value': utf8_to_b64(f'${{{var}:{dir_path}}}' if var is not None else dir_path)
            }
        } for p, var in _consul_paths.items()]

        response2 = await client.put(url, json=set_payload)
        if response2.status_code != 200:
            debug_msg(f'Error: {response2}')
            return False

        return True
    
    # @add_dependencies(_consul_init, _keycloak_client_secret, _keycloak_public_key, _keycloak_role_and_user)
    async def _consul_other(self, client: AsyncClient):
        url = f"{CONSUL_CONTAINER}/v1/txn"
        m = self.consul_keycloak.mapping
        debug_pp(m)
        payload_keycloak = [{
            'KV': {
                'Verb': 'set',
                'Key': k,
                'Value': utf8_to_b64(v),
            }
        } for k, v in m.items() if v]

        checks_b64 = {k: utf8_to_b64(v) for k, v in consul_checks.items()}
        payload_orchestrator_get = [{
            'KV': {
                'Verb': 'get-or-empty',
                'Key': k
            }
        } for k in checks_b64]
        
        task1 = client.put(url, json=payload_keycloak)
        task2 = client.put(url, json=payload_orchestrator_get)
        
        response1, response2 = await asyncio.gather(task1, task2)
        
        # debug_msg(f'{response1}')
        # debug_msg(f'{response2}')

        return_value = True
        if response1.status_code != 200:
            debug_msg(f'Error: {response1}')
            return_value = False
        
        if response2.status_code != 200:
            debug_msg(f'Error: {response2}')
            return False
        
        values = {x['KV']['Key']: b64_to_utf8(x['KV']['Value']) for x in response2.json()['Results']}

        changes = dict()
        for k, existing_v in values.items():
            if k not in checks_b64:
                continue
            
            correct_v = checks_b64[k]
            
            if correct_v != existing_v:
                changes[k] = correct_v
        
        if not len(changes):
            debug_msg("No changes")
            return return_value

        payload_changes = [{
            'KV': {
                'Verb': 'set',
                'Key': k,
                'Value': v,
            }
        } for k, v in changes.items()]

        response3 = await client.put(url, json=payload_changes)
        if response3.status_code != 200:
            debug_msg(f'Error: {response3}')
            return False

        return return_value
    pass

