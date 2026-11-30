"""Optional FastAPI transport. The SDK never imports this module."""

import asyncio
import hmac
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from chunkforge import Pipeline
from chunkforge.api.security import RateLimiter
from chunkforge.config.loader import loads_yaml
from chunkforge.config.schema import Config
from chunkforge.core.errors import ChunkForgeError
from chunkforge.intelligence.budget import BudgetLedger
from chunkforge.pipeline.engine import Result
from chunkforge.security.isolation import process_isolated

STATUS = {
    "resource_limit": 413,
    "unsupported_format": 415,
    "invalid_configuration": 422,
    "unprocessable_document": 422,
    "backend_unavailable": 503,
    "deadline_exceeded": 504,
}


class BodyLimit:
    def __init__(self, app: ASGIApp, maximum: int) -> None:
        self.app, self.maximum = app, maximum

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        count = 0
        too_large = False

        async def bounded_receive() -> Message:
            nonlocal count, too_large
            message = await receive()
            count += len(message.get("body", b""))
            if count > self.maximum:
                too_large = True
                raise ChunkForgeError("request body limit")
            return message

        async def bounded_send(message: Message) -> None:
            if not too_large:
                await send(message)

        try:
            await self.app(scope, bounded_receive, bounded_send)
        except Exception:
            if not too_large:
                raise
        if too_large:
            await JSONResponse(
                {"error": {"code": "resource_limit", "message": "request too large"}},
                status_code=413,
            )(scope, receive, send)


def create_app(
    config: Config | None = None,
    *,
    token: str | None = None,
    max_concurrency: int = 2,
    isolation: Literal["sandbox", "process", "inprocess"] = "sandbox",
    requests_per_minute: int = 60,
) -> FastAPI:
    policy = config or Config()
    if max_concurrency < 1:
        raise ValueError("max_concurrency must be positive")
    app = FastAPI(title="ChunkForge", version="0.6.0.dev0")
    app.add_middleware(BodyLimit, maximum=policy.limits.max_input_bytes + 131072)
    semaphore = asyncio.Semaphore(max_concurrency)
    ledger = BudgetLedger()
    rate_limiter = RateLimiter(requests_per_minute)

    @app.middleware("http")
    async def authenticate(request: Request, call_next: Callable[[Request], Awaitable[Any]]) -> Any:
        if token is not None and not hmac.compare_digest(
            request.headers.get("authorization", ""), "Bearer " + token
        ):
            return JSONResponse({"error": {"code": "unauthorized"}}, status_code=401)
        if request.url.path == "/chunk" and not rate_limiter.allow(
            request.client.host if request.client else "unknown"
        ):
            return JSONResponse(
                {"error": {"code": "rate_limit"}}, status_code=429, headers={"Retry-After": "60"}
            )
        response = await call_next(request)
        response.headers["X-Request-ID"] = str(uuid4())
        return response

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post(
        "/chunk",
        response_model=Result,
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {
                    "multipart/form-data": {
                        "schema": {
                            "type": "object",
                            "required": ["file"],
                            "properties": {
                                "file": {"type": "string", "format": "binary"},
                                "config_yaml": {"type": "string"},
                                "preset": {"type": "string", "enum": ["local"]},
                            },
                        }
                    }
                },
            }
        },
    )
    async def chunk(request: Request) -> JSONResponse:
        acquired = False
        try:
            try:
                await asyncio.wait_for(semaphore.acquire(), timeout=0.01)
                acquired = True
            except TimeoutError:
                return JSONResponse({"error": {"code": "concurrency_limit"}}, status_code=429)
            async with request.form(max_files=1, max_fields=2, max_part_size=65536) as form:
                if set(form.keys()) - {"file", "config_yaml", "preset"} or any(
                    len(form.getlist(key)) != 1 for key in form
                ):
                    return JSONResponse({"error": {"code": "invalid_multipart"}}, status_code=400)
                file = form.get("file")
                config_yaml, preset = form.get("config_yaml"), form.get("preset")
                if not isinstance(file, UploadFile) or (
                    config_yaml is not None and preset is not None
                ):
                    return JSONResponse({"error": {"code": "invalid_multipart"}}, status_code=400)
                effective = policy
                if preset not in (None, "local"):
                    return JSONResponse(
                        {"error": {"code": "invalid_configuration"}}, status_code=422
                    )
                if config_yaml is not None:
                    if not isinstance(config_yaml, str):
                        return JSONResponse(
                            {"error": {"code": "invalid_configuration"}}, status_code=422
                        )
                    candidate = loads_yaml(config_yaml)
                    candidate = candidate.model_copy(
                        update={
                            "parser": candidate.parser.model_copy(
                                update={"allowed_formats": policy.parser.allowed_formats}
                            )
                        }
                    )
                    if (
                        candidate.parser.enable_ocr != policy.parser.enable_ocr
                        or candidate.parser.enable_legacy != policy.parser.enable_legacy
                        or candidate.parser.enable_media != policy.parser.enable_media
                        or candidate.parser.whisper_model != policy.parser.whisper_model
                        or candidate.parser.enable_local_services
                        != policy.parser.enable_local_services
                        or candidate.intelligence.embeddings != policy.intelligence.embeddings
                        or candidate.intelligence.advanced != policy.intelligence.advanced
                        or candidate.chunking.tokenizer_path != policy.chunking.tokenizer_path
                    ):
                        return JSONResponse(
                            {
                                "error": {
                                    "code": "invalid_configuration",
                                    "message": "request cannot change server model assets",
                                }
                            },
                            status_code=422,
                        )
                    # Server ceilings take precedence over user-supplied request settings.
                    limits = {
                        key: min(value, getattr(policy.limits, key))
                        for key, value in candidate.limits.model_dump().items()
                    }
                    effective = candidate.model_copy(
                        update={"limits": type(policy.limits)(**limits)}
                    )
                data = await file.read(effective.limits.max_input_bytes + 1)
                filename = Path((file.filename or "document.txt").replace("\\", "/")).name
                if isolation == "inprocess":
                    result = await run_in_threadpool(
                        Pipeline(effective, budget=ledger).process_bytes, data, filename=filename
                    )
                else:
                    result = await run_in_threadpool(
                        process_isolated,
                        data,
                        filename=filename,
                        config=effective,
                        isolation=isolation,
                        budget=ledger,
                    )
                return JSONResponse(result.model_dump(mode="json"))
        except HTTPException:
            return JSONResponse({"error": {"code": "invalid_multipart"}}, status_code=400)
        except ChunkForgeError as exc:
            return JSONResponse(
                {"error": {"code": exc.code, "message": str(exc)}},
                status_code=STATUS.get(exc.code, 422),
            )
        except Exception:
            return JSONResponse(
                {"error": {"code": "internal_error", "message": "processing failed"}},
                status_code=500,
            )
        finally:
            if acquired:
                semaphore.release()

    return app
