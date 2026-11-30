import json

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import ChunkForgeError
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import decode, detect


class NotebookParser:
    name = "native_notebook"

    def supports(self, source: Source) -> bool:
        return detect(source) == "notebook"

    def capabilities(self) -> set[str]:
        return {"text", "code", "cells", "text_outputs"}

    def parse(self, source: Source, context: Context) -> Document:
        builder = DocumentBuilder(source, "notebook", "application/x-ipynb+json")
        try:
            notebook = json.loads(decode(source))
            if notebook.get("nbformat") != 4:
                raise ChunkForgeError("only notebook format 4 is supported")
            for index, cell in enumerate(notebook["cells"]):
                source_text = cell.get("source", "")
                text = "".join(source_text) if isinstance(source_text, list) else source_text
                builder.add(
                    text + "\n",
                    "code" if cell["cell_type"] == "code" else "paragraph",
                    location=SourceLocation(element_path=f"/cells/{index}/source"),
                )
                for number, output in enumerate(cell.get("outputs", [])):
                    path = f"/cells/{index}/outputs/{number}"
                    for key in ("text", "ename", "evalue", "traceback"):
                        if key in output:
                            value = output[key]
                            value = "".join(value) if isinstance(value, list) else str(value)
                            builder.add(
                                value + "\n", location=SourceLocation(element_path=path + "/" + key)
                            )
                    for mime, value in output.get("data", {}).items():
                        if mime.startswith("text/") or mime == "application/json":
                            if isinstance(value, list):
                                value = "".join(str(v) for v in value)
                            elif not isinstance(value, str):
                                value = json.dumps(value, ensure_ascii=False)
                            builder.add(
                                value + "\n",
                                location=SourceLocation(element_path=path + "/" + mime),
                            )
                        else:
                            builder.exclusions.append(
                                f"Non-text notebook output excluded: {path}/{mime}"
                            )
                if cell.get("attachments"):
                    builder.exclusions.append(f"Notebook attachments excluded: /cells/{index}")
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as exc:
            raise ChunkForgeError("invalid notebook structure") from exc
        builder.warnings.append("Code and HTML outputs are inert text; cells are never executed.")
        return builder.finish()
