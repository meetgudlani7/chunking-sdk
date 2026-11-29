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
