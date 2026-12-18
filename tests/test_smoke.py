"""Smoke tests: target reachable, list/detail shapes, login success."""
import math

import pytest

from api.schemas import LIST_USERS_SCHEMA, LOGIN_SCHEMA, SINGLE_USER_SCHEMA
from tests.helpers import assert_json_content_type, assert_schema

pytestmark = pytest.mark.smoke


def test_list_users(api):
    response = api.get("/users?page=2")
    assert response.status_code == 200
    assert_json_content_type(response)
    payload = response.json()
    assert_schema(payload, LIST_USERS_SCHEMA)

    assert payload["page"] == 2
    assert payload["per_page"] > 0
    assert 0 < len(payload["data"]) <= payload["per_page"]
    assert payload["total_pages"] == math.ceil(payload["total"] / payload["per_page"])
    ids = [user["id"] for user in payload["data"]]
    assert len(ids) == len(set(ids)), "list endpoint returned duplicate user ids"


def test_get_user(api):
    response = api.get("/users/2")
    assert response.status_code == 200
    assert_json_content_type(response)
    payload = response.json()
    assert_schema(payload, SINGLE_USER_SCHEMA)
    assert payload["data"]["id"] == 2


def test_login_success(api):
    response = api.post(
        "/login",
        json={"email": "eve.holt@reqres.in", "password": "cityslicka"},
    )
    assert response.status_code == 200
    assert_json_content_type(response)
    payload = response.json()
    assert_schema(payload, LOGIN_SCHEMA)
    assert payload["token"]
