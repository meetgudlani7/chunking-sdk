from email import policy
from email.parser import BytesParser

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import ChunkForgeError
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import detect


class EmailParser:
    name = "native_email"

    def supports(self, source: Source) -> bool:
        return detect(source) == "email"

    def capabilities(self) -> set[str]:
        return {"text", "mime_paths", "headers", "attachment_diagnostics"}

    def parse(self, source: Source, context: Context) -> Document:
        message = BytesParser(policy=policy.default).parsebytes(source.data)
        builder = DocumentBuilder(source, "email", "message/rfc822")
        for index, (key, value) in enumerate(message.items()):
            builder.add(
                f"{key}: {value}\n",
                "header",
                location=SourceLocation(element_path=f"/headers/{index}"),
            )
        for index, part in enumerate(message.walk()):
            if index > 10000:
                raise ChunkForgeError("too many MIME parts")
            if part.is_multipart():
                continue
            path = f"/mime/{index}"
            if part.get_content_disposition() == "attachment" or part.get_filename():
                builder.exclusions.append(f"Attachment excluded by policy: {path}")
                continue
            if part.get_content_maintype() != "text":
                builder.exclusions.append(f"Non-text MIME body excluded: {path}")
                continue
            payload = part.get_payload(decode=True)
            if payload is None:
                continue
            if not isinstance(payload, bytes):
                raise ChunkForgeError("MIME payload is not decoded bytes")
            try:
                text = payload.decode(part.get_content_charset() or "utf-8", errors="strict")
            except (UnicodeError, LookupError) as exc:
                raise ChunkForgeError("invalid MIME text encoding") from exc
            builder.add(
                text + "\n",
                location=SourceLocation(element_path=path),
                metadata={"mime": part.get_content_type()},
            )
            if part.defects:
                builder.warnings.append(f"MIME decoding defects reported at {path}")
        builder.warnings.append(
            "All text alternatives retained; HTML inert; attachments never opened."
        )
        return builder.finish()
