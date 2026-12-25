import time
import httpx
import traceback

from starlette.middleware.base import BaseHTTPMiddleware


class TraceonMiddleware(BaseHTTPMiddleware):

    def __init__(
        self,
        app,
        application_name="Unknown Application",
        traceon_url="http://127.0.0.1:8000"
    ):
        super().__init__(app)

        self.application_name = application_name
        self.traceon_url = traceon_url.rstrip("/")

    async def send_monitoring_event(self, payload):

        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                await client.post(
                    f"{self.traceon_url}/monitor",
                    json=payload
                )

        except httpx.HTTPError as error:
            print("Traceon monitoring failed:", error)

    async def dispatch(self, request, call_next):

        start_time = time.perf_counter()

        error_message = None
        error_type = None
        stack_trace = None

        try:
            response = await call_next(request)

            status_code = response.status_code

            if status_code >= 500:
                error_message = f"HTTP {status_code} error"

        except Exception as error:

            status_code = 500
            error_message = str(error)
            error_type = type(error).__name__

            stack_trace = traceback.format_exc()[-2000:]

            response_time = (
                time.perf_counter() - start_time
            ) * 1000

            payload = {
                "application": self.application_name,
                "endpoint": request.url.path,
                "method": request.method,
                "response_time": round(response_time, 2),
                "status_code": status_code,
                "error_message": error_message,
                "error_type": error_type,
                "stack_trace": stack_trace
            }

            await self.send_monitoring_event(payload)

            raise

        response_time = (
            time.perf_counter() - start_time
        ) * 1000

        payload = {
            "application": self.application_name,
            "endpoint": request.url.path,
            "method": request.method,
            "response_time": round(response_time, 2),
            "status_code": status_code,
            "error_message": error_message,
            "error_type": error_type,
            "stack_trace": stack_trace
        }

        await self.send_monitoring_event(payload)

        return response