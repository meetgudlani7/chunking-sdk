"""Opt-in LibreOffice conversion, restricted to a native sandbox worker."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.element import TablePayload
from chunkforge.core.errors import BackendUnavailable, ChunkForgeError, ResourceLimit
from chunkforge.core.source import Source, stable_id
from chunkforge.parsers.detect import detect


def rebase(document: Document, original: Source) -> Document:
    ids = {
        e.id: stable_id("el", original.source_hash, e.order, e.source[0].char_start or 0)
        for e in document.elements
    }
    elements = []
    for element in document.elements:
        payload = element.payload
        if isinstance(payload, TablePayload):
            payload = payload.model_copy(
                update={
                    "cells": tuple(
                        c.model_copy(update={"element_id": ids[c.element_id]})
                        for c in payload.cells
                    ),
                    "caption_ids": tuple(ids[c] for c in payload.caption_ids),
                }
            )
        elements.append(
            element.model_copy(
                update={
                    "id": ids[element.id],
                    "parent_id": ids[element.parent_id] if element.parent_id else None,
                    "child_ids": tuple(ids[c] for c in element.child_ids),
                    "payload": payload,
                }
            )
        )
    return document.model_copy(
        update={
            "id": stable_id("doc", original.source_hash, "legacy"),
            "filename": Path(original.filename).name,
            "source_hash": original.source_hash,
            "elements": tuple(elements),
            "root_ids": tuple(ids[i] for i in document.root_ids),
            "metadata": {
                **document.metadata,
                "converted_from": Path(original.filename).suffix,
                "parse_coverage": "partial",
                "exclusions": ["Legacy conversion fidelity unverified"],
            },
            "diagnostics": (
                *document.diagnostics,
                "LibreOffice conversion; fidelity must be checked against original.",
            ),
        }
    )


class LegacyParser:
    name = "libreoffice"

    def supports(self, source: Source) -> bool:
        return detect(source) == "legacy"

    def capabilities(self) -> set[str]:
        return {"conversion", "text", "requires_native_sandbox"}

    def parse(self, source: Source, context: Context) -> Document:
        if os.environ.get("CHUNKFORGE_NATIVE_SANDBOX") != "1":
            raise BackendUnavailable("legacy conversion requires native sandbox execution")
        binary = shutil.which("libreoffice") or shutil.which("soffice")
        if binary is None:
            raise BackendUnavailable("install LibreOffice explicitly for legacy conversion")
        suffix = Path(source.filename).suffix.lower()
        target = {".doc": "docx", ".xls": "xlsx", ".ppt": "pptx"}.get(suffix)
        if target is None:
            raise ChunkForgeError("unsupported legacy container type")
        with tempfile.TemporaryDirectory(prefix="chunkforge-convert-") as directory:
            scratch = Path(directory)
            profile = scratch / "profile"
            (profile / "user").mkdir(parents=True)
            (profile / "user/registrymodifications.xcu").write_text(
                '<?xml version="1.0"?><oor:items xmlns:oor="http://openoffice.org/2001/registry">'
                '<item oor:path="/org.openoffice.Office.Common/Security/Scripting">'
                '<prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop>'
                '<prop oor:name="DisableMacrosExecution" oor:op="fuse"><value>true</value></prop>'
                "</item></oor:items>"
            )
            input_file = scratch / ("input" + suffix)
            input_file.write_bytes(source.data)
            try:
                subprocess.run(
                    [
                        binary,
                        "-env:UserInstallation=" + profile.as_uri(),
                        "--headless",
                        "--nologo",
                        "--nodefault",
                        "--norestore",
                        "--convert-to",
                        target,
                        "--outdir",
                        str(scratch),
                        str(input_file),
                    ],
                    check=True,
                    timeout=25,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except (subprocess.SubprocessError, OSError) as exc:
                raise BackendUnavailable("legacy converter failed or timed out") from exc
            output = scratch / ("input." + target)
            if not output.is_file():
                raise ChunkForgeError("legacy conversion did not produce a supported document")
            if output.stat().st_size > 100 * 1024 * 1024:
                raise ResourceLimit("converted document size limit")
            from chunkforge.parsers.base import Parser
            from chunkforge.parsers.native.docx import DOCXParser
            from chunkforge.parsers.native.pptx import PPTXParser
            from chunkforge.parsers.native.xlsx import XLSXParser

            parsers: dict[str, Parser] = {
                "docx": DOCXParser(),
                "xlsx": XLSXParser(),
                "pptx": PPTXParser(),
            }
            document = parsers[target].parse(
                Source(filename=output.name, data=output.read_bytes()), context
            )
            return rebase(document, source)
