from django.conf import settings


class CabecerasSeguridad:
    """Política de contenido (CSP) cuando Django sirve también el frontend, sin nginx delante.
    La tipografía va incluida en la app, así que todo es 'self'. (Con nginx, la pone nginx.)"""

    CSP = "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        respuesta = self.get_response(request)
        if settings.FRONTEND_DIST:
            respuesta.headers.setdefault("Content-Security-Policy", self.CSP)
        return respuesta
