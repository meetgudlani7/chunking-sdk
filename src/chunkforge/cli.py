"""CLI uses the same public pipeline as the SDK and API."""

import os
from pathlib import Path
from typing import Annotated

import typer

from chunkforge import Pipeline
from chunkforge.core.errors import ChunkForgeError

app = typer.Typer(no_args_is_help=True)


@app.command()
def chunk(
    file: Path,
    config: Path | None = None,
    output: Annotated[Path | None, typer.Option()] = None,
    isolated: bool = False,
) -> None:
    """Produce source-linked JSON chunks from a local document."""
    try:
        engine = Pipeline.from_yaml(config) if config else Pipeline()
        if isolated:
            from chunkforge.security.isolation import process_isolated

            with file.open("rb") as stream:
                data = stream.read(engine.config.limits.max_input_bytes + 1)
            result = process_isolated(data, filename=file.name, config=engine.config)
        else:
            result = engine.process(file)
        content = result.model_dump_json(indent=2)
        if output:
            output.write_text(content + "\n", encoding="utf-8")
        else:
            typer.echo(content)
    except (ChunkForgeError, OSError) as exc:
        typer.echo(f"{getattr(exc, 'code', 'io_error')}: {exc}", err=True)
        raise typer.Exit(1) from exc


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000, config: Path | None = None) -> None:
    """Serve the optional API. Public binding requires CHUNKFORGE_API_TOKEN."""
    token = os.environ.get("CHUNKFORGE_API_TOKEN")
    if host not in {"127.0.0.1", "localhost", "::1"} and not token:
        raise typer.BadParameter("public binding requires CHUNKFORGE_API_TOKEN")
    try:
        import uvicorn

        from chunkforge.api.app import create_app
    except ImportError as exc:
        typer.echo("Install chunkforge[api] to serve", err=True)
        raise typer.Exit(1) from exc
    policy = Pipeline.from_yaml(config).config if config else None
    uvicorn.run(create_app(policy, token=token), host=host, port=port)


models = typer.Typer(help="Explicit local model setup; processing never downloads models.")
app.add_typer(models, name="models")


@models.command("fetch")
def models_fetch(
    destination: Path, repo: str = "BAAI/bge-small-en-v1.5", revision: str = "main"
) -> None:
    from chunkforge.intelligence.models import fetch_model

    typer.echo(str(fetch_model(repo, destination, revision)))


if __name__ == "__main__":
    app()
