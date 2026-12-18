import pytest

from api.client import ReqResClient


@pytest.fixture(scope="session")
def api():
    client = ReqResClient.from_env()
    yield client
    client.close()
