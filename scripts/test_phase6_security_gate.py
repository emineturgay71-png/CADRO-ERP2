"""Static gates for the production-hardening Compose and image configuration."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCKERFILE = ROOT / "cadro" / "Dockerfile"
COMPOSE = ROOT / "cadro" / "docker-compose.yml"
NGINX = ROOT / "cadro" / "nginx" / "cadro.conf"
SERVER = ROOT / "cadro" / "nginx" / "cadro-server.inc"


class Phase6SecurityGate(unittest.TestCase):
    def test_final_image_does_not_install_embedded_daemons(self):
        text = DOCKERFILE.read_text(encoding="utf-8")
        packages = re.search(r"apt-get install -y --no-install-recommends \\\n(?P<body>.*?)(?:\n\s*&& apt-get clean)", text, re.DOTALL)
        self.assertIsNotNone(packages, "could not locate system package installation")
        body = packages.group("body")
        self.assertNotIn("redis-server", body)
        self.assertNotIn(" cron ", f" {body} ")


    def test_compose_services_drop_privileges(self):
        text = COMPOSE.read_text(encoding="utf-8")
        for service in ("db:", "redis-cache:", "redis-queue:", "redis-socketio:", "bench:", "socketio:", "worker:", "scheduler:", "backup:", "control-plane:", "nginx:"):
            start = text.index(f"  {service}")
            match = re.search(r"\n  \S", text[start + 3:])
            end = start + 3 + match.start() if match else len(text)
            block = text[start:end]
            self.assertIn("no-new-privileges:true", block, service)
            self.assertRegex(block, r"cap_drop:\s*\n\s*- ALL", service)


    def test_nginx_has_api_rate_limit_and_security_headers(self):
        nginx = NGINX.read_text(encoding="utf-8")
        server = SERVER.read_text(encoding="utf-8")
        self.assertIn("zone=cadro_api", nginx)
        self.assertIn("limit_req zone=cadro_api", server)
        for header in ("X-Frame-Options", "X-Content-Type-Options", "Referrer-Policy"):
            self.assertIn(header, server)


    def test_sensitive_runtime_paths_are_ignored(self):
        ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for pattern in ("cadro/secrets/", "cadro/certs/", "cadro/backups/", "sites/", "*.pem", "*.db"):
            self.assertIn(pattern, ignore)
