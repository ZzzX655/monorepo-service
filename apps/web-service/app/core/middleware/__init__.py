import inspect

from fastapi import FastAPI

from app.core.middleware import response, process_time, cors, logging

MIDDLEWARES = [
    cors.MIDDLEWARE,
    process_time.MIDDLEWARE,
    response.MIDDLEWARE,
    logging.MIDDLEWARE,
]


def register_middleware(app: FastAPI) -> None:
    for callable_obj, kwargs in MIDDLEWARES:
        if inspect.isclass(callable_obj):
            app.add_middleware(callable_obj, **kwargs)
        else:
            app.middleware("http")(callable_obj, **kwargs)


__all__ = ["register_middleware"]
