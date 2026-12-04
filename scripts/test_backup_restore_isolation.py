#!/usr/bin/env python3
"""Disposable backup/restore isolation drill for two temporary tenants."""

from __future__ import annotations

import json
import secrets
import subprocess
import tempfile
from pathlib import Path

BENCH = Path("/home/frappe/cadro-data/frappe-bench")


def run(*args: str, check: bool = True, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(args, cwd=BENCH, text=True, capture_output=True, check=False, env=env)
    if check and result.returncode:
        raise RuntimeError(f"command failed: {args[0]} (exit={result.returncode})")
    return result.stdout


def provision(site: str, db_password: str, install_app: bool = True) -> None:
    run(
        "bench", "new-site", site, "--db-type", "mariadb", "--db-host", "db", "--db-port", "3306",
        "--db-root-password", db_password, "--admin-password", "temporary-not-logged",
        "--mariadb-root-username", "root", "--mariadb-user-host-login-scope", "%", "--no-mariadb-socket",
    )
    if install_app:
        run("bench", "--site", site, "install-app", "erpnext")


def insert_marker(site: str, marker: str) -> str:
    args = json.dumps([{"doctype": "ToDo", "description": marker, "status": "Open"}])
    output = run("bench", "--site", site, "execute", "frappe.client.insert", "--args", args)
    return json.loads(output.strip().splitlines()[-1])["name"]


def cleanup(site: str, db_password: str) -> None:
    if not (BENCH / "sites" / site / "site_config.json").is_file():
        return
    run("bench", "drop-site", site, "--force", "--no-backup", "--db-root-password", db_password, check=False)


def main() -> int:
    db_password = Path("/run/secrets/db_password").read_text(encoding="utf-8").strip()
    suffix = secrets.token_hex(4)
    source = f"phase5-source-{suffix}.localhost"
    other = f"phase5-other-{suffix}.localhost"
    restored = f"phase5-restored-{suffix}.localhost"
    sites = [source, other, restored]
    try:
        provision(source, db_password)
        provision(other, db_password)
        source_marker = f"phase5-source-marker-{suffix}"
        other_marker = f"phase5-other-marker-{suffix}"
        source_name = insert_marker(source, source_marker)
        insert_marker(other, other_marker)

        backup_root = Path("/tmp") / f"phase5-backup-{suffix}"
        backup_root.mkdir(parents=True, exist_ok=False)
        run("bash", "/home/frappe/scripts/backup_site.sh", source, str(backup_root))
        backups = sorted(backup_root.glob(f"{source}-*"), key=lambda path: path.stat().st_mtime, reverse=True)
        if not backups:
            raise RuntimeError("source backup was not created")

        # Restore imports the source database/app state; the target only needs a site shell.
        provision(restored, db_password, install_app=False)
        run(
            "bash", "/home/frappe/scripts/restore_site.sh", restored, str(backups[0]),
            check=True,
            env={
                **__import__("os").environ,
                "DB_PASSWORD_FILE": "/run/secrets/db_password",
                "CADRO_RESTORE_CONFIRM": f"RESTORE-{restored}",
            },
        )
        restored_rows = run(
            "bench", "--site", restored, "execute", "frappe.db.get_value", "--args",
            json.dumps(["ToDo", source_name, "description"]),
        )
        if source_marker not in restored_rows:
            raise RuntimeError("restored tenant is missing its own marker")
        other_rows = run("bench", "--site", restored, "execute", "frappe.db.exists", "--args", json.dumps(["ToDo", {"description": other_marker}]))
        result_lines = other_rows.strip().splitlines()
        result_line = result_lines[-1].strip().lower() if result_lines else "none"
        if result_line not in {"none", "null", ""}:
            raise RuntimeError("restored source contains another tenant marker")
        print("Backup/restore isolation drill passed.")
        return 0
    finally:
        for site in reversed(sites):
            cleanup(site, db_password)


if __name__ == "__main__":
    raise SystemExit(main())
