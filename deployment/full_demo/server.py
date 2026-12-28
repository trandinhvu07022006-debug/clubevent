"""Serve the original Django application on the isolated GREEN loopback origin."""
import logging
import os
import re
import socket
import subprocess
import sys
from logging.handlers import RotatingFileHandler

from .environment import HOME, ORIGIN_PORT, REDIS_PORT
from .provision import configure_app


def local_connections(event, args):
    if event == "socket.connect":
        address = args[1]
        if not isinstance(address, tuple) or address[:2] not in {("127.0.0.1",18951),("127.0.0.1",REDIS_PORT)}:
            raise PermissionError("External service unavailable in GREEN")
    elif event == "socket.getaddrinfo" and args[0] not in (None, "localhost", "127.0.0.1"):
        raise PermissionError("External name resolution unavailable in GREEN")


def serve():
    from django.core.wsgi import get_wsgi_application
    from waitress import create_server
    from .environment import private
    from .provision import start_cache
    start_cache(private())
    configure_app()
    application = get_wsgi_application()
    sha = subprocess.check_output(["git","rev-parse","HEAD"], text=True).strip()
    logger = logging.getLogger("kmg.green.trace")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.addHandler(RotatingFileHandler(HOME/"logs/trace.log",maxBytes=262144,backupCount=2))


    def traced(environ, start_response):
        trace = environ.get("HTTP_X_REQUEST_ID","")
        if re.fullmatch(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}",trace):
            logger.info("%s %s",sha,trace)
        return application(environ, start_response)

    server = create_server(traced, host="127.0.0.1", port=ORIGIN_PORT, url_scheme="https",
             threads=6, max_request_body_size=2*1024*1024)
    sys.addaudithook(local_connections)
    server.run()


if __name__ == "__main__":
    serve()

