"""Low-concurrency Locust smoke test for the public ReqRes API.

Safety:
- Only GETs + a login POST are issued; no create/update/delete calls.
- Intended for 5 users / 20 seconds or less against the shared demo.
- Do not raise --users / --run-time without checking the ReqRes daily quota.

Run:
    locust -f perf/locustfile.py --headless -u 5 -r 1 -t 20s \
        --csv=perf/results/reqres-perf --only-summary
"""
import os

from locust import HttpUser, between, task

BASE_URL = os.getenv("REQRES_BASE_URL", "https://reqres.in/api")
LOGIN_EMAIL = "eve.holt@reqres.in"
LOGIN_PASSWORD = "cityslicka"


class ReqResPerfUser(HttpUser):
    host = BASE_URL
    wait_time = between(1, 2)

    def on_start(self):
        headers = {
            "Accept": "application/json",
            "User-Agent": "reqres-api-perf/1.0",
        }
        api_key = os.getenv("REQRES_API_KEY", "").strip()
        if api_key:
            headers["x-api-key"] = api_key
        self.client.headers.update(headers)

    @task(5)
    def list_users(self):
        with self.client.get(
            "/users?page=2", name="GET /users?page=2", catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"unexpected status {response.status_code}")
                return
            try:
                payload = response.json()
            except ValueError:
                response.failure("response is not valid JSON")
                return
            if payload.get("page") != 2 or not isinstance(payload.get("data"), list):
                response.failure("unexpected pagination payload")
                return
            response.success()

    @task(3)
    def get_user(self):
        with self.client.get(
            "/users/2", name="GET /users/2", catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"unexpected status {response.status_code}")
                return
            try:
                payload = response.json()
            except ValueError:
                response.failure("response is not valid JSON")
                return
            if payload.get("data", {}).get("id") != 2:
                response.failure("unexpected user payload")
                return
            response.success()

    @task(2)
    def missing_user(self):
        # Negative path: 404 is the expected result, so mark it as success.
        with self.client.get(
            "/users/23", name="GET /users/23 (expected 404)", catch_response=True
        ) as response:
            if response.status_code != 404:
                response.failure(f"expected 404, got {response.status_code}")
                return
            response.success()

    @task(2)
    def login(self):
        with self.client.post(
            "/login",
            json={"email": LOGIN_EMAIL, "password": LOGIN_PASSWORD},
            name="POST /login",
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"unexpected status {response.status_code}")
                return
            try:
                payload = response.json()
            except ValueError:
                response.failure("response is not valid JSON")
                return
            if not payload.get("token"):
                response.failure("missing token in login response")
                return
            response.success()
