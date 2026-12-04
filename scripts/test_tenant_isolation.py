#!/usr/bin/env python3
"""Disposable two-tenant isolation smoke test for the local Frappe bench.

Run inside the bench container after copying this script to the container:
    python scripts/test_tenant_isolation.py --base-url http://nginx:8001

The script never uses the pilot site. It creates two temporary sites, verifies
that their databases and authenticated sessions are independent, and removes
both sites in a finally block. Passwords and response bodies are never printed.
"""

from __future__ import annotations

import argparse
import http.cookiejar
import json
import re
import secrets
import string
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

BENCH_PATH = Path("/home/frappe/cadro-data/frappe-bench")
SITE_PREFIX = "phase2"


class IsolationFailure(RuntimeError):
    """Raised when a cross-tenant invariant is violated."""


@dataclass(frozen=True)
class Tenant:
    site: str
    password: str
    db_name: str


@dataclass(frozen=True)
class Session:
    jar: http.cookiejar.CookieJar
    csrf: str


def random_password() -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(32))


def run_bench(*args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["bench", "--site", *args],
        cwd=BENCH_PATH,
        text=True,
        capture_output=True,
        check=False,
    )
    if check and result.returncode:
        detail = (result.stderr.strip() or result.stdout.strip())[-300:]
        raise IsolationFailure(f"bench operation failed: {args[0]}: {detail}")
    return result.stdout


def site_db_name(site: str) -> str:
    config = BENCH_PATH / "sites" / site / "site_config.json"
    if not config.is_file():
        raise IsolationFailure(f"site config was not created: {site}")
    import json

    return str(json.loads(config.read_text(encoding="utf-8"))["db_name"])


def provision(site: str, password: str, db_password: str) -> Tenant:
    subprocess.run(
        [
            "bench",
            "new-site",
            site,
            "--db-type",
            "mariadb",
            "--db-host",
            "db",
            "--db-port",
            "3306",
            "--db-root-password",
            db_password,
            "--admin-password",
            password,
            "--mariadb-root-username",
            "root",
            "--mariadb-user-host-login-scope",
            "%",
            "--no-mariadb-socket",
        ],
        cwd=BENCH_PATH,
        text=True,
        capture_output=True,
        check=True,
    )
    run_bench(site, "install-app", "erpnext")
    return Tenant(site, password, site_db_name(site))


def request(
    base_url: str,
    site: str,
    path: str,
    jar: http.cookiejar.CookieJar | None = None,
    data: bytes | None = None,
    content_type: str = "application/x-www-form-urlencoded",
    csrf_token: str | None = None,
):
    cookie_jar = jar if jar is not None else http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}{path}",
        data=data,
        headers={"Host": site, "Content-Type": content_type} if data else {"Host": site},
        method="POST" if data else "GET",
    )
    if csrf_token:
        request.add_header("X-Frappe-CSRF-Token", csrf_token)
    try:
        with opener.open(request, timeout=10) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()
    except urllib.error.URLError as error:
        raise IsolationFailure(f"HTTP request failed for {site}: {error.reason}") from error


def login(base_url: str, tenant: Tenant) -> Session:
    jar = http.cookiejar.CookieJar()
    payload = urllib.parse.urlencode({"usr": "Administrator", "pwd": tenant.password}).encode()
    status, body = request(base_url, tenant.site, "/api/method/login", jar, payload)
    if status != 200:
        raise IsolationFailure(f"login failed for temporary tenant {tenant.site}")
    csrf = ""
    try:
        message = json.loads(body).get("message", {})
        csrf = str(message.get("csrf_token", "")) if isinstance(message, dict) else ""
    except (ValueError, TypeError):
        pass
    if not csrf:
        app_status, app_body = request(base_url, tenant.site, "/app", jar)
        if app_status == 200:
            match = re.search(rb'csrf_token["\']?\s*[:=]\s*["\']([^"\']+)', app_body)
            csrf = match.group(1).decode() if match else ""
    if not csrf:
        raise IsolationFailure(f"login did not return a CSRF token for {tenant.site}")
    return Session(jar, csrf)


def logged_user(base_url: str, site: str, session: Session) -> str:
    status, body = request(base_url, site, "/api/method/frappe.auth.get_logged_user", session.jar)
    if status != 200:
        return f"<http-error:{status}>"
    try:
        return str(json.loads(body)["message"])
    except (ValueError, KeyError, TypeError) as error:
        raise IsolationFailure(f"unexpected auth response for {site}") from error


def create_todo(base_url: str, tenant: Tenant, session: Session, marker: str) -> str:
    document = json.dumps([{"doctype": "ToDo", "description": marker, "status": "Open"}])
    output = run_bench(tenant.site, "execute", "frappe.client.insert", "--args", document)
    try:
        return str(json.loads(output.strip().splitlines()[-1])["name"])
    except (ValueError, KeyError, TypeError, IndexError) as error:
        raise IsolationFailure(f"unexpected document response for {tenant.site}") from error


def get_document(base_url: str, site: str, session: Session, name: str) -> tuple[int, bytes]:
    return request(base_url, site, f"/api/resource/ToDo/{urllib.parse.quote(name, safe='')}", session.jar)


def cleanup(site: str, db_password: str) -> None:
    result = subprocess.run(
        [
            "bench",
            "drop-site",
            site,
            "--force",
            "--no-backup",
            "--db-root-password",
            db_password,
        ],
        cwd=BENCH_PATH,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise IsolationFailure(f"cleanup failed for temporary site {site}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a disposable two-tenant isolation smoke test")
    parser.add_argument("--base-url", default="http://nginx:8001")
    parser.add_argument("--db-password-file", default="/run/secrets/db_password")
    args = parser.parse_args()

    suffix = secrets.token_hex(4)
    tenants: list[Tenant] = []
    db_password = Path(args.db_password_file).read_text(encoding="utf-8").strip()
    names = [f"{SITE_PREFIX}-a-{suffix}.localhost", f"{SITE_PREFIX}-b-{suffix}.localhost"]
    try:
        for name in names:
            tenants.append(provision(name, random_password(), db_password))

        if tenants[0].db_name == tenants[1].db_name:
            raise IsolationFailure("temporary tenants share a database name")

        first_jar = login(args.base_url, tenants[0])
        second_jar = login(args.base_url, tenants[1])
        first_on_a = logged_user(args.base_url, tenants[0].site, first_jar)
        second_on_b = logged_user(args.base_url, tenants[1].site, second_jar)
        first_on_b = logged_user(args.base_url, tenants[1].site, first_jar)
        second_on_a = logged_user(args.base_url, tenants[0].site, second_jar)
        if first_on_a != "Administrator":
            raise IsolationFailure("tenant A login did not establish an Administrator session")
        if second_on_b != "Administrator":
            raise IsolationFailure("tenant B login did not establish an Administrator session")
        if not (first_on_b == "Guest" or first_on_b.startswith("<http-error:")):
            raise IsolationFailure(f"tenant A session was accepted by tenant B (user={first_on_b!r})")
        if not (second_on_a == "Guest" or second_on_a.startswith("<http-error:")):
            raise IsolationFailure(f"tenant B session was accepted by tenant A (user={second_on_a!r})")

        marker = f"phase3-{suffix}-tenant-a"
        document_name = create_todo(args.base_url, tenants[0], first_jar, marker)
        cross_status, cross_body = get_document(args.base_url, tenants[1].site, second_jar, document_name)
        if cross_status == 200 and marker.encode() in cross_body:
            raise IsolationFailure("tenant B read tenant A's marker document")

        print("Tenant isolation smoke test passed: separate databases, sessions, and documents.")
        return 0
    finally:
        for tenant in reversed(tenants):
            cleanup(tenant.site, db_password)


if __name__ == "__main__":
    raise SystemExit(main())
