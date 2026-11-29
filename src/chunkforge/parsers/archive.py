"""Bounded archive inspection; never extract members to the filesystem."""

from io import BytesIO
from pathlib import PurePosixPath
from stat import S_ISLNK
from zipfile import BadZipFile, ZipFile

from chunkforge.core.errors import ChunkForgeError, ResourceLimit


def open_archive(data: bytes, maximum: int = 100 * 1024 * 1024) -> ZipFile:
    try:
        archive = ZipFile(BytesIO(data))
        infos = archive.infolist()
        if len(infos) > 10000 or sum(i.file_size for i in infos) > maximum:
            raise ResourceLimit("archive expanded size/member limit")
        names: set[str] = set()
        for info in infos:
            path = PurePosixPath(info.filename.replace("\\", "/"))
            if (
                path.is_absolute()
                or ".." in path.parts
                or ":" in info.filename
                or S_ISLNK(info.external_attr >> 16)
                or info.filename in names
            ):
                raise ChunkForgeError("unsafe archive member")
            if info.flag_bits & 1:
                raise ChunkForgeError("encrypted archive is unsupported")
            if info.file_size > max(1024 * 1024, info.compress_size * 1000):
                raise ResourceLimit("archive compression ratio limit")
            names.add(info.filename)
        return archive
    except BadZipFile as exc:
        raise ChunkForgeError("invalid ZIP container") from exc
