"""Shared assertion helpers."""
from jsonschema import Draft202012Validator


def assert_json_content_type(response) -> None:
    content_type = response.headers.get("content-type", "")
    assert content_type.startswith("application/json"), (
        f"expected JSON response, got content-type={content_type!r}"
    )


def assert_schema(payload, schema) -> None:
    Draft202012Validator(schema).validate(payload)
