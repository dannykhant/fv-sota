"""Registry of executable Python -> Dafny examples."""

from __future__ import annotations

from examples.base import Example
from examples.fixtures.application_aggregation import EXAMPLE as application_aggregation
from examples.fixtures.composite_key import EXAMPLE as composite_key
from examples.fixtures.exists_in import EXAMPLE as exists_in
from examples.fixtures.limit_top_n import EXAMPLE as limit_top_n
from examples.fixtures.n_plus_one import EXAMPLE as n_plus_one
from examples.fixtures.not_in_anti_join import EXAMPLE as not_in_anti_join
from examples.fixtures.or_to_union import EXAMPLE as or_to_union
from examples.fixtures.predicate_pushdown import EXAMPLE as predicate_pushdown
from examples.fixtures.projection_pushdown import EXAMPLE as projection_pushdown
from examples.fixtures.query_batching import EXAMPLE as query_batching

EXAMPLES: tuple[Example, ...] = (
    n_plus_one,
    query_batching,
    predicate_pushdown,
    projection_pushdown,
    application_aggregation,
    exists_in,
    not_in_anti_join,
    or_to_union,
    limit_top_n,
    composite_key,
)

BY_NAME = {example.name: example for example in EXAMPLES}


def get(name: str) -> Example:
    try:
        return BY_NAME[name]
    except KeyError as exc:
        raise KeyError(f"unknown example: {name}") from exc
