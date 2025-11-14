from general_tools import read_and_assert_global

CONSUL_CONTAINER = "http://consul:8500"
CONSUL_INIT_PATH = "/code/other/consul_init.json"
KEYCLOAK_CONTAINER = "http://keycloak:8080"

WINDOWS_PREFIX = read_and_assert_global("WINDOWS_PREFIX")
UNIX_PREFIX = read_and_assert_global("UNIX_PREFIX")
DEFAULT_IMPORT_PATH = read_and_assert_global("DEFAULT_IMPORT_PATH")
DEFAULT_EXPORT_PATH = read_and_assert_global("DEFAULT_EXPORT_PATH")

KEYCLOAK_ADMIN_UN = read_and_assert_global("KC_ADMIN_USERNAME")
KEYCLOAK_ADMIN_PW = read_and_assert_global("KC_ADMIN_PASSWORD")
KEYCLOAK_MASTER_REALM = read_and_assert_global("KC_MASTER_REALM")

KEYCLOAK_REPORTNET_REALM = read_and_assert_global("KC_RN_REALM")
KEYCLOAK_REPORTNET_ROLE = read_and_assert_global("KC_RN_ADMIN_ROLE")
KEYCLOAK_REPORTNET_UN = read_and_assert_global("KC_RN_ADMIN_DEFAULT_USERNAME")
KEYCLOAK_REPORTNET_PW = read_and_assert_global("KC_RN_ADMIN_DEFAULT_PASSWORD")

debug_mode = read_and_assert_global("DEBUG_MODE") == "true"
