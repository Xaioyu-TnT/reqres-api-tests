"""User CRUD contract tests (ReqRes simulates persistence)."""
import uuid

from api.schemas import (
    CREATE_USER_SCHEMA,
    PATCH_USER_SCHEMA,
    UPDATE_USER_SCHEMA,
)
from tests.helpers import assert_json_content_type, assert_schema


def test_create_user(api):
    name = f"qa-user-{uuid.uuid4().hex[:8]}"
    response = api.post("/users", json={"name": name, "job": "QA Engineer"})
    assert response.status_code == 201
    assert_json_content_type(response)
    payload = response.json()
    assert_schema(payload, CREATE_USER_SCHEMA)
    assert payload["name"] == name
    assert payload["job"] == "QA Engineer"
    assert payload["id"]


def test_update_user_put(api):
    response = api.put(
        "/users/2",
        json={"name": "Janet Updated", "job": "QA Engineer"},
    )
    assert response.status_code == 200
    assert_json_content_type(response)
    payload = response.json()
    assert_schema(payload, UPDATE_USER_SCHEMA)
    assert payload["name"] == "Janet Updated"
    assert payload["job"] == "QA Engineer"


def test_patch_user(api):
    response = api.patch("/users/2", json={"job": "QA Lead"})
    assert response.status_code == 200
    assert_json_content_type(response)
    payload = response.json()
    assert_schema(payload, PATCH_USER_SCHEMA)
    assert payload["job"] == "QA Lead"


def test_delete_user(api):
    response = api.delete("/users/2")
    assert response.status_code == 204
    assert response.content == b"", "204 response should have an empty body"
