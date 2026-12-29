import logging,ipaddress,uuid
from logging.handlers import RotatingFileHandler
from runtime_c import *
from deployment.full_demo.server import local_connections
from django.core.wsgi import get_wsgi_application
from waitress import create_server
provision.start_cache(env.private())
setup()
application=get_wsgi_application()
logger=logging.getLogger('kmg.access.c')
logger.propagate=False
logger.setLevel(logging.INFO)
logger.addHandler(RotatingFileHandler(HOME/'logs/edge.log',maxBytes=2048000,backupCount=3))
def app(environ,start):
    trace=environ.get('HTTP_X_REQUEST_ID','')
    if not re.fullmatch(r'[a-f0-9-]{36}',trace):trace=str(uuid.uuid4())
    environ['HTTP_HOST']=HOST
    for key in list(environ):
        if key.startswith(('HTTP_CF_','HTTP_X_FORWARDED','HTTP_FORWARDED')):environ.pop(key)
    try:environ['REMOTE_ADDR']=str(ipaddress.ip_address(environ.pop('HTTP_X_KMG_CLIENT','127.0.0.1')))
    except ValueError:start("400 Bad Request",[]);return [b'']
    def begin(status,headers,exc_info=None):
        if not environ['PATH_INFO'].startswith('/static/'):logger.info('%s %s %s %s',SHA,trace,environ['REQUEST_METHOD'],status[:3])
        headers.append(('X-KMG-Application','access-c'))
        return start(status,headers,exc_info)
    return application(environ,begin)
server=create_server(app,host='127.0.0.1',port=env.ORIGIN_PORT,url_scheme='https',threads=8,max_request_body_size=2097152)
from deployment.access_c.gmail import acceptance_network_guard
sys.addaudithook(acceptance_network_guard(local_connections))
server.run()
