from .recursive import RecursiveChunker


class StructuralChunker(RecursiveChunker):
    """Recursive packing within heading-bounded regions supplied by the planner."""

    name = "structural"
