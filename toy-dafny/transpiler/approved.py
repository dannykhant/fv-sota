"""Reviewed adapter ASTs admitted by the initial pattern transpiler.

The initial release supports these exact adapter shapes. The hash is over the
complete CPython FunctionDef AST (including decorator/default/annotation
structure), with source locations omitted. Any behavior change is rejected
until its lowering and proof mapping are reviewed and explicitly admitted.
"""

from __future__ import annotations

import ast
import hashlib

from transpiler.errors import TranspileError


_APPROVED: dict[tuple[str, str, str], str] = {
    (
        "n_plus_one",
        "fn_x",
        "fn_x",
    ): "08d184e8ff3e50574e53fb002900428238751e9a7145afecf70692691ebf1225",
    (
        "n_plus_one",
        "fn_y",
        "fn_y",
    ): "fc67788690631e620de4af9a6c4ccf2b3f395ce2b1aae18a553299fff6457f91",
    (
        "query_batching",
        "fn_x",
        "fn_x",
    ): "fa0e94eda05755cf1b9a7218fe4b74d7952e715d2d09ea10b6ba075cb622c538",
    (
        "query_batching",
        "fn_y",
        "fn_y",
    ): "392f33fa33f53707d4744ef46d2ed4bb44b17c7b15bd218ae21cb6de1a285c04",
    (
        "predicate_pushdown",
        "fn_x",
        "fn_x",
    ): "e8809b3c3a2074f131009580828e5f9a267886215e240b36e497648a58bac0f2",
    (
        "predicate_pushdown",
        "fn_y",
        "fn_y",
    ): "2b50990e69bc1ef6436a5498f56a3cbfdeba6ccc9fbe6a369fd50384c296d494",
    (
        "projection_pushdown",
        "fn_x",
        "fn_x",
    ): "cbb99da95cb46e0776a1fd7569785e0429879259a54ab5f02f82caec5aac4ebe",
    (
        "projection_pushdown",
        "fn_y",
        "fn_y",
    ): "a8a3e0c3d7a471d632ce104d3b7490b5e4fc9a253db50d3e4cc8948231e1c1dc",
    (
        "application_aggregation",
        "fn_x",
        "fn_x",
    ): "5ace6b421616b4de5d3cba7f47ed1fe7af193e213cc14ad70786197803a29cbe",
    (
        "application_aggregation",
        "fn_y",
        "fn_y",
    ): "06d8be9c2aa8a6037ce21c0bb88d40b27492fe59fa85b87f0a24c0e5ac1c1385",
    (
        "exists_in",
        "fn_x",
        "fn_x",
    ): "7beceeef1706458e54829809def564c2923c560601cabd425cb3b2c2335a4ce6",
    (
        "exists_in",
        "fn_y",
        "fn_y",
    ): "f1ed41722989e4107d6e7f9282c5665370c598a282493d81953032c931c3ebfd",
    (
        "not_in_anti_join",
        "fn_x",
        "fn_x",
    ): "62a5be2591ba20c39b7020d69fe4b6998fbf70caf2d258cd917d63de6e5ebf95",
    (
        "not_in_anti_join",
        "fn_y",
        "fn_y",
    ): "c313acc65e05986e317a516c3a7ff7ffad308d75501ba096eb4acedad8a0eb43",
    (
        "or_to_union",
        "fn_x",
        "fn_x",
    ): "4027f87549b038e0175f79d45c8daf371de03f6f44a666e90391b25d3acadec4",
    (
        "or_to_union",
        "fn_y",
        "fn_y",
    ): "0c37671b87826e972e93034bcb02a4bed4f47f1360802a0a32d90312582a6fbe",
    (
        "limit_top_n",
        "fn_x",
        "fn_x",
    ): "09bdc7a37f17ca90ea10c65738c74be8a17adab2a382d9813928482ed50bcc9b",
    (
        "limit_top_n",
        "fn_y",
        "fn_y",
    ): "f37f8bbe8430b91f458d4a621053bc5cfddca990b42ae7419b38a9701d8e7b56",
    (
        "composite_key_batch_lookup",
        "fn_x",
        "fn_x",
    ): "5470a52cec681e094563e690a358c1739e1a9387a4737cfc156c31d85a4ce273",
    (
        "composite_key_batch_lookup",
        "fn_y",
        "fn_y",
    ): "564c40a5b8c1d6831ae4428f373b29be348339a3fdc4503405d5be5e07332be3",
    (
        "n_plus_one",
        "fn_y",
        "fn_y_missing_default",
    ): "909baaf8ee87ebdc292711df412ac2276c70d2441e6d36c8c8e689375cd5c0ac",
    (
        "n_plus_one",
        "fn_y",
        "fn_y_drop_empty_groups",
    ): "0da94ffcaff7e15bdd999b8c23eb1ba7274192278d0f8a7fdb785d7680f9622f",
    (
        "n_plus_one",
        "fn_y",
        "fn_y_no_empty_guard",
    ): "bac66872a0561d95f7676e8d18601f78cd89fee4485b1a945d68b125671815b0",
}


def verify_approved_function(pattern: str, role: str, fdef: ast.FunctionDef) -> None:
    key = (pattern, role, fdef.name)
    expected = _APPROVED.get(key)
    actual = hashlib.sha256(
        ast.dump(fdef, include_attributes=False).encode("utf-8")
    ).hexdigest()
    if expected is None or actual != expected:
        raise TranspileError(
            f"{fdef.name} has no reviewed Dafny lowering for pattern {pattern!r}; "
            "its function AST changed or is not in the admitted set",
            rule="unreviewed-function-shape",
            line=fdef.lineno,
        )
