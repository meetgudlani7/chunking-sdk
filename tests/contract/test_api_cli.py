import pytest
from typer.testing import CliRunner

from chunkforge.cli import app
from chunkforge.config.schema import Config, Limits


def client(config: Config | None = None, token: str | None = None):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from chunkforge.api.app import create_app

    return TestClient(create_app(config, token=token))


def test_api_sdk_contract() -> None:
    response = client().post("/chunk", files={"file": ("x.txt", b"hello", "text/plain")})
    assert response.status_code == 200
    assert response.json()["chunks"][0]["content"] == "hello"
    assert response.json()["coverage"]["ratio"] == 1


def test_api_policy_and_auth() -> None:
    assert client(token="test").post("/chunk").status_code == 401
    assert client().post("/chunk", files={"file": ("x.bad", b"hello")}).status_code == 415
    assert client().post("/chunk").status_code == 400
    assert (
        client()
        .post(
            "/chunk",
            files={"file": ("x.txt", b"hello")},
            data={"preset": "local", "config_yaml": "{}"},
        )
        .status_code
        == 400
    )
    assert (
        client(Config(limits=Limits(max_input_bytes=2)))
        .post("/chunk", files={"file": ("x.txt", b"hello")}, data={"config_yaml": "{}"})
        .status_code
        == 413
    )
    assert (
        client()
        .post("/chunk", files={"file": ("x.txt", b"hello")}, data={"config_yaml": "unsafe: true"})
        .status_code
        == 422
    )


def test_cli(tmp_path) -> None:
    file, output = tmp_path / "x.txt", tmp_path / "result.json"
    file.write_text("hello")
    response = CliRunner().invoke(app, ["chunk", str(file), "--output", str(output)])
    assert response.exit_code == 0, response.output
    assert "hello" in output.read_text()
    response = CliRunner().invoke(
        app, ["serve", "--host", "0.0.0.0"], env={"CHUNKFORGE_API_TOKEN": ""}
    )
    assert response.exit_code != 0


def test_api_rate_limit_and_openapi() -> None:
    from fastapi.testclient import TestClient

    from chunkforge.api.app import create_app

    with TestClient(create_app(requests_per_minute=1, isolation="inprocess")) as http:
        assert http.post("/chunk", files={"file": ("x.txt", b"x")}).status_code == 200
        response = http.post("/chunk", files={"file": ("x.txt", b"x")})
        assert response.status_code == 429
        assert response.headers["retry-after"] == "60"
        schema = http.get("/openapi.json").json()
        assert "multipart/form-data" in schema["paths"]["/chunk"]["post"]["requestBody"]["content"]


def test_request_body_limit_without_content_length() -> None:
    http = client(Config(limits=Limits(max_input_bytes=1)))
    response = http.post(
        "/chunk",
        content=iter([b"x" * 65536] * 3),
        headers={"content-type": "application/octet-stream"},
    )
    # Unsupported multipart can be rejected before reading body; no document reaches a parser.
    assert response.status_code in (400, 413)


def test_api_cannot_enable_hosted_provider_or_choose_model_path() -> None:
    for config in (
        "intelligence: {embeddings: {model_dir: /etc}}",
        "intelligence: {advanced: {allow_remote: true}}",
        "parser: {enable_ocr: true}",
    ):
        response = client().post(
            "/chunk", files={"file": ("x.txt", b"hello")}, data={"config_yaml": config}
        )
        assert response.status_code == 422


def test_concurrency_rejection_and_capacity_recovery(monkeypatch) -> None:
    import threading
    from concurrent.futures import ThreadPoolExecutor

    from fastapi.testclient import TestClient

    from chunkforge import Pipeline
    from chunkforge.api.app import create_app

    entered, release = threading.Event(), threading.Event()
    original = Pipeline.process_bytes

    def blocked(self, data, *, filename):
        entered.set()
        assert release.wait(5), "test did not release occupied worker"
        return original(self, data, filename=filename)

    monkeypatch.setattr(Pipeline, "process_bytes", blocked)
    with TestClient(create_app(max_concurrency=1, isolation="inprocess")) as http:
        with ThreadPoolExecutor(max_workers=1) as pool:
            first = pool.submit(http.post, "/chunk", files={"file": ("a.txt", b"first")})
            try:
                assert entered.wait(5)
                rejected = http.post("/chunk", files={"file": ("b.txt", b"second")})
                assert rejected.status_code == 429
                assert rejected.json()["error"]["code"] == "concurrency_limit"
            finally:
                release.set()
            assert first.result(timeout=5).status_code == 200
        recovered = http.post("/chunk", files={"file": ("c.txt", b"third")})
        assert recovered.status_code == 200
        assert recovered.json()["coverage"]["ratio"] == 1


def test_container_policy_requires_auth_and_rejects_native_formats(monkeypatch) -> None:
    import runpy

    from fastapi.testclient import TestClient

    factory = runpy.run_path("deploy/docker/container_app.py")["factory"]
    monkeypatch.delenv("CHUNKFORGE_API_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="required"):
        factory()
    monkeypatch.setenv("CHUNKFORGE_API_TOKEN", "synthetic-container-token")
    with TestClient(factory()) as http:
        assert http.post("/chunk").status_code == 401
        headers = {"Authorization": "Bearer synthetic-container-token"}
        response = http.post("/chunk", files={"file": ("x.txt", b"text")}, headers=headers)
        assert response.status_code == 200
        blocked = http.post(
            "/chunk",
            files={"file": ("x.pdf", b"%PDF-1.7")},
            headers=headers,
            data={"config_yaml": "parser: {allowed_formats: [pdf]}"},
        )
        assert blocked.status_code == 415
