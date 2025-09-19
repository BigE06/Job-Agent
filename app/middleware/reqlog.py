import time, secrets, logging
from starlette.middleware.base import BaseHTTPMiddleware

class RequestLogMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.logger_req  = logging.getLogger("app.req")        # short line
        self.logger_reqs = logging.getLogger("app.requests")   # detailed line

    async def dispatch(self, request, call_next):
        start = time.perf_counter()
        rid = secrets.token_hex(6)

        response = None
        try:
            response = await call_next(request)
            return response
        finally:
            duration = time.perf_counter() - start
            ms = int(duration * 1000)

            # HTMX header capture (headers are case-insensitive)
            h = request.headers
            extra = []
            if h.get("HX-Request"):      extra.append("hx=1")
            if h.get("HX-Trigger"):      extra.append(f"trig={h.get('HX-Trigger')}")
            if h.get("HX-Target"):       extra.append(f"target={h.get('HX-Target')}")
            if h.get("HX-Trigger-Name"): extra.append(f"name={h.get('HX-Trigger-Name')}")
            suffix = (" " + " ".join(extra)) if extra else ""

            status = getattr(response, "status_code", 0)

            # detailed request line (id + method + path + timing)
            self.logger_reqs.info(f"{rid} {request.method} {request.url.path} {ms}ms -" + suffix)

            # compact summary (method path -> status in X ms)
            self.logger_req.info(f"{request.method} {request.url.path} -> {status} in {ms:.1f} ms" + suffix)

            # (optional) nginx-style variant if you like grepping it
            self.logger_req.info(f"{rid} {request.method} {request.url.path} {status} - - - {ms}ms" + suffix)
