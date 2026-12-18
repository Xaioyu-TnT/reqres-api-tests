"""Authentication and registration tests."""
import pytest

from api.schemas import REGISTER_SCHEMA
from tests.helpers import assert_json_content_type, assert_schema


@pytest.mark.negative
def test_login_missing_password(api):
    response = api.post("/login", json={"email": "eve.holt@reqres.in"})
    assert response.status_code == 400
    assert_json_content_type(response)
    assert response.json()["error"] == "Missing password"


def test_register_success(api):
    response = api.post(
        "/register",
        json={"email": "eve.holt@reqres.in", "password": "pistol"},
    )
    assert response.status_code == 200
    assert_json_content_type(response)
    payload = response.json()
    assert_schema(payload, REGISTER_SCHEMA)
    assert payload["id"] > 0
    assert payload["token"]


@pytest.mark.negative
def test_register_missing_password(api):
    response = api.post("/register", json={"email": "sydney@fife"})
    assert response.status_code == 400
    assert_json_content_type(response)
    assert response.json()["error"] == "Missing password"
