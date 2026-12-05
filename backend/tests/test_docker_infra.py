"""Regression tests for Docker networking & volume sync (infra layer).

These tests guard against the two Docker integration issues found during
end-to-end validation:

1. Uvicorn binding to ``127.0.0.1`` *inside* the backend container instead of
   ``0.0.0.0`` — which prevents Docker port forwarding from routing host
   traffic into the container (host-facing ``docker-compose.yml`` ports stay
   on ``127.0.0.1`` only).

2. The named Docker volume ``frontend_node_modules`` going out of sync with
   ``frontend/package.json`` — the frontend container must run ``npm install``
   on startup before launching the Vite dev server.

Tests are deterministic and run offline: they parse ``docker-compose.yml`` and
the ``Dockerfile`` files as text (no Docker daemon, no network). PyYAML is
used when available for structured access, with plain string checks as the
primary assertion mechanism.
"""

from __future__ import annotations

from pathlib import Path

import pytest

# Repository root: backend/tests/test_docker_infra.py -> parents[2] == <repo_root>
REPO_ROOT = Path(__file__).resolve().parents[2]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _find_cmd_line(dockerfile_text: str) -> str | None:
    """Return the CMD instruction line from a Dockerfile text, or None."""
    for line in dockerfile_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("CMD ") or stripped.startswith('CMD ['):
            return stripped
    return None


def _load_compose(compose_text: str):
    """Load docker-compose.yml using PyYAML (installed in the test env)."""
    import yaml  # type: ignore

    data = yaml.safe_load(compose_text) or {}
    return data.get("services", {}) or {}


class TestContainerInternalBindVsHostLoopback:
    """AC-14: container-internal bind vs host loopback exposure."""

    def test_backend_dockerfile_binds_uvicorn_to_0_0_0_0(self):
        dockerfile = REPO_ROOT / "backend" / "Dockerfile"
        assert dockerfile.is_file(), f"{dockerfile} not found"
        text = _read(dockerfile)

        cmd_line = _find_cmd_line(text)
        assert cmd_line is not None, "Dockerfile has no CMD instruction"
        # In JSON-array CMD form, "--host" and "0.0.0.0" are separate elements;
        # both must be present and "127.0.0.1" must be absent.
        assert '"--host"' in cmd_line, (
            f"Uvicorn CMD must specify --host, got: {cmd_line}"
        )
        assert '"0.0.0.0"' in cmd_line, (
            f"Uvicorn CMD must bind to 0.0.0.0 inside container, got: {cmd_line}"
        )
        assert '"127.0.0.1"' not in cmd_line, (
            f"Uvicorn CMD must not bind to 127.0.0.1 inside container, got: {cmd_line}"
        )

    def test_compose_ports_bind_only_to_127_0_0_1(self):
        compose = REPO_ROOT / "docker-compose.yml"
        assert compose.is_file(), f"{compose} not found"
        text = _read(compose)

        # All host-facing ports must be bound to 127.0.0.1 only
        expected = [
            '"127.0.0.1:6333:6333"',  # qdrant
            '"127.0.0.1:8000:8000"',  # backend
            '"127.0.0.1:5173:5173"',  # frontend
        ]
        for port_str in expected:
            assert port_str in text, (
                f"docker-compose.yml must publish port {port_str} bound to 127.0.0.1"
            )

        # Stronger: no host port may be published on 0.0.0.0
        assert "0.0.0.0:" not in text, (
            "docker-compose.yml must not publish any host port on 0.0.0.0"
        )

        # Structured check via PyYAML: every service port must start with 127.0.0.1
        services = _load_compose(text)
        for svc_name in ("qdrant", "backend", "frontend"):
            assert svc_name in services, f"service '{svc_name}' not found in docker-compose.yml"
            ports = services[svc_name].get("ports", []) or []
            for port_entry in ports:
                assert isinstance(port_entry, str), (
                    f"service '{svc_name}' port entry must be a string, got {type(port_entry)}"
                )
                assert port_entry.startswith("127.0.0.1:"), (
                    f"service '{svc_name}' port {port_entry!r} must bind to 127.0.0.1"
                )


class TestFrontendNodeModulesReconciliation:
    """Frontend named-volume node_modules reconciliation at container startup."""

    def test_frontend_command_runs_npm_install_before_vite(self):
        compose = REPO_ROOT / "docker-compose.yml"
        assert compose.is_file(), f"{compose} not found"
        text = _read(compose)

        services = _load_compose(text)
        assert "frontend" in services, "service 'frontend' not found in docker-compose.yml"
        svc = services["frontend"]

        command = svc.get("command")
        assert command is not None, "frontend service must define a command"
        # PyYAML parses the JSON-array command into a Python list of strings
        if isinstance(command, list):
            command_str = " ".join(command)
        else:
            command_str = str(command)

        assert "npm install" in command_str, (
            "frontend service command must run npm install on startup "
            "to reconcile node_modules with package.json"
        )
        assert "--host 0.0.0.0" in command_str, (
            "frontend service command must start Vite dev server on 0.0.0.0"
        )

        # Order: npm install must appear before --host 0.0.0.0
        npm_install_pos = command_str.find("npm install")
        host_pos = command_str.find("--host 0.0.0.0")
        assert npm_install_pos != -1, "npm install not found in frontend command"
        assert host_pos != -1, "--host 0.0.0.0 not found in frontend command"
        assert npm_install_pos < host_pos, (
            "npm install must appear before --host 0.0.0.0 in frontend command "
            "so dependencies are installed before Vite starts"
        )

    def test_frontend_service_mounts_named_volume_node_modules(self):
        compose = REPO_ROOT / "docker-compose.yml"
        assert compose.is_file(), f"{compose} not found"
        text = _read(compose)

        services = _load_compose(text)
        assert "frontend" in services, "service 'frontend' not found in docker-compose.yml"
        svc = services["frontend"]

        volumes = svc.get("volumes", []) or []
        assert any(
            isinstance(v, str) and v == "frontend_node_modules:/app/node_modules"
            for v in volumes
        ), (
            "frontend service must mount named volume frontend_node_modules on /app/node_modules"
        )

        # Volume must be declared at top level
        assert "frontend_node_modules:" in text, (
            "frontend_node_modules named volume must be declared in top-level volumes"
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
