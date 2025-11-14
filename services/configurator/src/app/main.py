from typing import Union, Annotated
import asyncio
import json

from fastapi import FastAPI, Request, status, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .configurator import Configurator
from .debug_tools import debug_msg, debug_pp
from . import (
    KEYCLOAK_REPORTNET_UN,
    KEYCLOAK_REPORTNET_PW,
    WINDOWS_PREFIX,
    UNIX_PREFIX,
    DEFAULT_IMPORT_PATH,
    DEFAULT_EXPORT_PATH,
    KEYCLOAK_ADMIN_UN,
    KEYCLOAK_ADMIN_PW,
)


app = FastAPI()
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")
configurator = Configurator()

role_choices= {
    'Admin': None,
    'Custodian': ['custodian', 'requester'],
    'Requester': ['requester'],
    'Reporter': ['provider'],
}


def backslash_to_slash(text: str):
    return text.replace('/', '\\')


def slash_to_double_slash(text: str):
    return text.replace("\\", "\\\\")


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse(request, name="pages/home.html")


@app.get("/conf", response_class=HTMLResponse)
async def configurations(request: Request):
    context={
        'unix_import': f'{UNIX_PREFIX}/{DEFAULT_IMPORT_PATH}',
        'unix_export': f'{UNIX_PREFIX}/{DEFAULT_EXPORT_PATH}',
        'windows_import': backslash_to_slash(f'{WINDOWS_PREFIX}/{DEFAULT_IMPORT_PATH}'),
        'windows_export': backslash_to_slash(f'{WINDOWS_PREFIX}/{DEFAULT_EXPORT_PATH}'),
        'rn_un': KEYCLOAK_REPORTNET_UN,
        'rn_pw': KEYCLOAK_REPORTNET_PW,
    }
    return templates.TemplateResponse(request, name="pages/configurations.html",
                                      context=context)


@app.post("/conf", response_class=RedirectResponse)
async def do_cobfigurtions(
    import_path: Annotated[str, Form()],
    export_path: Annotated[str, Form()],
    rn_user: Annotated[str, Form()],
    rn_pass: Annotated[str, Form()],
    consul_json_init: UploadFile = File(...),
    consul_init: bool = Form(False),
    update_user_if_exists: bool = Form(False),
):
    try:
        consul_data = json.load(consul_json_init.file)
        debug_pp(consul_data)
        if consul_data:
            configurator.consul_json = consul_data
    except Exception:
        pass
    configurator.import_path = import_path
    configurator.export_path = export_path
    configurator.kc_rn_username = rn_user
    configurator.kc_rn_password = rn_pass
    configurator.consul_init = consul_init
    configurator.update_user_if_exists = update_user_if_exists
    await configurator.do_work()
    # return {
    #     'import_path': configurator.import_path,
    #     'export_path': configurator.export_path,
    #     'kc_rn_username': configurator.kc_rn_username,
    #     'kc_rn_password': configurator.kc_rn_password,
    #     'consul_init': configurator.consul_init,
    #     'update_user_if_exists': configurator.update_user_if_exists,
    #     'contents': consul_data,
    # }
    return RedirectResponse("/after_init", status_code=status.HTTP_302_FOUND)


@app.get('/after_init')
def after_init(request: Request):
    context = {
        'admin_user': KEYCLOAK_ADMIN_UN,
        'admin_password': KEYCLOAK_ADMIN_PW,
    }
    return templates.TemplateResponse(request, name="pages/after_init.html",
                                      context=context)

    
@app.get("/add_user")
async def add_user_get(request: Request):
    context = {
        'choices': list(sorted(role_choices.keys()))
    }
    return templates.TemplateResponse(request, name="pages/add_user.html",
                                      context=context)
    
    
@app.post("/add_user", response_class=RedirectResponse)
async def add_user_post(
    username: str = Form(),
    password: str = Form(),
    role_choice: str = Form(),
):
    roles = role_choices.get(role_choice)
    await configurator.add_user(username, password, roles)
    return RedirectResponse("/done", status_code=status.HTTP_302_FOUND)


@app.get('/done')
def done(request: Request):
    return templates.TemplateResponse(request, name="pages/done.html")

