from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError
from yaml.events import AliasEvent, CollectionEndEvent, CollectionStartEvent

from chunkforge.core.errors import InvalidConfiguration

from .schema import Config


class UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        result: dict[Any, Any] = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in result:
                raise InvalidConfiguration("configuration keys must be unique strings")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def loads_yaml(text: str) -> Config:
    if len(text.encode("utf-8")) > 65536:
        raise InvalidConfiguration("YAML exceeds 64 KiB")
    try:
        depth = 0
        for event in yaml.parse(text, Loader=yaml.SafeLoader):
            if isinstance(event, AliasEvent):
                raise InvalidConfiguration("YAML aliases are disabled")
            if isinstance(event, CollectionStartEvent):
                depth += 1
                if depth > 16:
                    raise InvalidConfiguration("YAML nesting exceeds 16")
            elif isinstance(event, CollectionEndEvent):
                depth -= 1
        data = yaml.load(text, Loader=UniqueLoader)

        def tuples(value: Any) -> Any:
            if isinstance(value, list):
                return tuple(tuples(item) for item in value)
            if isinstance(value, dict):
                return {key: tuples(item) for key, item in value.items()}
            return value

        return Config.model_validate(tuples({} if data is None else data), strict=True)
    except (yaml.YAMLError, ValidationError, TypeError) as exc:
        raise InvalidConfiguration("invalid YAML configuration") from exc


def load_yaml(path: str | Path) -> Config:
    with Path(path).open("rb") as stream:
        data = stream.read(65537)
    if len(data) > 65536:
        raise InvalidConfiguration("YAML exceeds 64 KiB")
    try:
        return loads_yaml(data.decode("utf-8"))
    except UnicodeError as exc:
        raise InvalidConfiguration("configuration must be UTF-8") from exc
