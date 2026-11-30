from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from chunkforge.intelligence.advanced import Advice

from chunkforge.config.schema import PlanningConfig, StrategyName
from chunkforge.core.document import Document
from chunkforge.core.element import HeadingPayload
from chunkforge.core.errors import ChunkForgeError
from chunkforge.domains.local import classify

from .regions import Region, regions


@dataclass(frozen=True)
class PlannedRegion:
    region: Region
    strategy: StrategyName
    domain: str = "general"
    reason: str = "default"


def plan_regions(
    document: Document,
    config: PlanningConfig,
    capabilities: frozenset[str] = frozenset(),
    advice: "Advice | None" = None,
) -> tuple[PlannedRegion, ...]:
    if not config.rules and advice is None:
        return tuple(
            PlannedRegion(r, config.override or config.default)
            for r in regions(
                document, (config.override or config.default) in {"structural", "semantic"}
            )
        )
    by_id = {e.id: e for e in document.elements}
    heading_stack: list[tuple[int, str, str]] = []
    result: list[PlannedRegion] = []
    previous_group = ""
    cursor = 0
    for element in document.elements:
        if not element.text:
            continue
        if len(element.source) != 1:
            raise ChunkForgeError("planner requires one canonical range per text element")
        a, b = element.source[0].char_start, element.source[0].char_end
        if a is None or b is None or a != cursor:
            raise ChunkForgeError("text elements must partition canonical text")
        cursor = b
        if isinstance(element.payload, HeadingPayload):
            while heading_stack and heading_stack[-1][0] >= element.payload.level:
                heading_stack.pop()
            heading_stack.append((element.payload.level, element.id, element.text.strip()))
        kind = element.kind
        group = heading_stack[-1][1] if heading_stack else ""
        parent = element.parent_id
        while parent:
            ancestor = by_id[parent]
            if ancestor.kind == "table":
                kind, group = "table", ancestor.id
                break
            parent = ancestor.parent_id
        evidence = classify(
            " ".join(h[2] for h in heading_stack) + " " + element.text, (element.id,)
        )
        domain = config.domain or (advice.domain if advice else evidence.domain)
        strategy, reason = config.default, "default"
        for index, rule in enumerate(config.rules):
            when = rule.when
            if (
                (when.element_type is None or when.element_type == kind)
                and (when.domain is None or when.domain == domain)
                and (when.has_headings is None or when.has_headings == bool(heading_stack))
                and (when.capability is None or when.capability in capabilities)
                and (when.min_confidence <= evidence.confidence or config.domain is not None)
            ):
                strategy, reason = rule.use, f"rule:{index}"
                break
        if reason == "default" and advice:
            for suggestion in advice.strategy_suggestions:
                if suggestion.element_id == element.id:
                    strategy, reason = suggestion.strategy, "provider advice"
                    break
        if config.override:
            strategy, reason = config.override, "explicit override"
        path = tuple(h[2] for h in heading_stack)
        current = PlannedRegion(Region(document, a, b, path), strategy, domain, reason)
        if (
            result
            and not (advice and element.id in advice.boundary_ids)
            and group == previous_group
            and result[-1].strategy == strategy
            and result[-1].region.end == a
            and result[-1].region.section_path == path
        ):
            old = result.pop()
            current = PlannedRegion(
                Region(document, old.region.start, b, path), strategy, domain, reason
            )
        result.append(current)
        previous_group = group
    if cursor != len(document.original_text):
        raise ChunkForgeError("planner did not cover all text")
    return tuple(result)
