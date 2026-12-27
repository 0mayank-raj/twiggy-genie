import os
import httpx

from contextvars import ContextVar

BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
)

current_token = ContextVar("current_token", default=None)


async def api_request(method, path, **kwargs):
    token = current_token.get()

    if not token:
        return {
            "error": "Authentication required. Provide a valid Bearer token."
        }

    headers = {
        "Authorization": f"Bearer {token}"
    }

    try:
        async with httpx.AsyncClient(
            base_url=BACKEND_URL,
            timeout=30
        ) as client:

            response = await client.request(
                method,
                path,
                headers=headers,
                **kwargs
            )

            try:
                data = response.json()
            except ValueError:
                data = response.text

            if response.is_error:
                return {
                    "error": True,
                    "status_code": response.status_code,
                    "detail": data
                }

            return data

    except httpx.RequestError as exc:
        return {
            "error": True,
            "detail": f"Backend connection failed: {str(exc)}"
        }