"""Negative-path tests for unknown resources."""
import pytest

from tests.helpers import assert_json_content_type

pytestmark = pytest.mark.negative


def test_get_unknown_user_returns_404(api):
    response = api.get("/users/23")
    assert response.status_code == 404
    assert_json_content_type(response)


def test_get_unknown_resource_returns_404(api):
    response = api.get("/unknown/23")
    assert response.status_code == 404
    assert_json_content_type(response)
