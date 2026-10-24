"""Request dependencies shared by all workspace routers."""
from fastapi import Request


def get_database(request: Request):
    return request.app.state.database
