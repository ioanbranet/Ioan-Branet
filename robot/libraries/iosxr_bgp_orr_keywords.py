"""Robot Framework keyword library for IOS-XR BGP ORR automation."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from robot.api.deco import keyword, library


@library(scope="SUITE")
class IOSXRBgpOrrKeywords:
    """Keywords for render/deploy/post-check of IOS-XR BGP ORR config."""

    def __init__(self) -> None:
        self.data: dict[str, Any] = {}
        self.rendered_config: str = ""
        self.command_outputs: dict[str, str] = {}

    @keyword("Load Variables File")
    def load_variables_file(self, variables_file: str) -> None:
        """Load YAML variables used by template and tests."""
        path = Path(variables_file)
        if not path.exists():
            raise AssertionError(f"Variables file does not exist: {variables_file}")

        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise AssertionError("Variables file must contain a top-level mapping.")
        self.data = loaded

    @keyword("Get Value")
    def get_value(self, dotted_path: str) -> Any:
        """Get nested value from loaded variables using dotted path syntax."""
        if not self.data:
            raise AssertionError("No variables are loaded. Run 'Load Variables File' first.")

        current: Any = self.data
        for key in dotted_path.split("."):
            if not isinstance(current, dict) or key not in current:
                raise AssertionError(f"Path not found in variables data: {dotted_path}")
            current = current[key]
        return current

    @keyword("Render BGP ORR Config")
    def render_bgp_orr_config(self, template_file: str) -> str:
        """Render IOS-XR BGP ORR config from loaded data and template file."""
        if not self.data:
            raise AssertionError("No variables are loaded. Run 'Load Variables File' first.")

        template_path = Path(template_file)
        if not template_path.exists():
            raise AssertionError(f"Template file does not exist: {template_file}")

        env = Environment(
            loader=FileSystemLoader(str(template_path.parent)),
            trim_blocks=True,
            lstrip_blocks=True,
            undefined=StrictUndefined,
        )
        template = env.get_template(template_path.name)
        self.rendered_config = template.render(**self.data).rstrip() + "\n"
        return self.rendered_config

    @keyword("Get Rendered Config")
    def get_rendered_config(self) -> str:
        """Return latest rendered configuration text."""
        if not self.rendered_config:
            raise AssertionError("No rendered config found. Run 'Render BGP ORR Config' first.")
        return self.rendered_config

    @keyword("Save Rendered Config")
    def save_rendered_config(self, destination: str) -> str:
        """Persist rendered config to local file."""
        if not self.rendered_config:
            raise AssertionError("No rendered config found. Run 'Render BGP ORR Config' first.")
        path = Path(destination)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.rendered_config, encoding="utf-8")
        return str(path)

    @keyword("Apply Config To IOSXR")
    def apply_config_to_iosxr(
        self,
        host: str,
        username: str,
        password: str = "",
        port: int | str = 22,
        dry_run: bool | str = True,
    ) -> str:
        """Push rendered config to IOS-XR over SSH and commit changes."""
        if not self.rendered_config:
            raise AssertionError("No rendered config found. Run 'Render BGP ORR Config' first.")

        if self._to_bool(dry_run):
            return "DRY_RUN: Config deployment skipped."

        cli_script = f"configure\n{self.rendered_config}\ncommit\nend\n"
        return self._ssh_execute(
            host=host,
            username=username,
            password=password,
            port=int(port),
            command="",
            stdin_data=cli_script,
        )

    @keyword("Run Show Command")
    def run_show_command(
        self,
        host: str,
        username: str,
        command: str,
        password: str = "",
        port: int | str = 22,
        dry_run: bool | str = True,
        mock_file: str = "",
    ) -> str:
        """Collect show command output from device or local mock file."""
        if self._to_bool(dry_run):
            if not mock_file:
                raise AssertionError("Provide mock_file when dry_run is True.")
            mock_path = Path(mock_file)
            if not mock_path.exists():
                raise AssertionError(f"Mock output file does not exist: {mock_file}")
            output = mock_path.read_text(encoding="utf-8")
            self.command_outputs[command] = output
            return output

        output = self._ssh_execute(
            host=host,
            username=username,
            password=password,
            port=int(port),
            command=command,
        )
        self.command_outputs[command] = output
        return output

    @keyword("BGP Neighbor Should Be Established")
    def bgp_neighbor_should_be_established(self, output: str, neighbor: str) -> None:
        """Validate neighbor line exists and is not in a failed BGP state."""
        failed_states = ("idle", "active", "connect", "opensent", "openconfirm")
        for line in output.splitlines():
            if line.strip().startswith(neighbor):
                line_lower = line.lower()
                if any(state in line_lower for state in failed_states):
                    raise AssertionError(
                        f"BGP neighbor {neighbor} is not established. Line: {line}"
                    )
                return
        raise AssertionError(f"BGP neighbor {neighbor} was not found in output.")

    @keyword("ORR Group Should Exist")
    def orr_group_should_exist(self, output: str, group_name: str) -> None:
        """Validate ORR group is present in running BGP configuration."""
        pattern = rf"optimal-route-reflection\s+group\s+{re.escape(group_name)}\b"
        if not re.search(pattern, output):
            raise AssertionError(f"ORR group {group_name} was not found in output.")

    def _ssh_execute(
        self,
        host: str,
        username: str,
        password: str,
        port: int,
        command: str,
        stdin_data: str | None = None,
    ) -> str:
        """Execute SSH command with optional stdin payload."""
        remote = f"{username}@{host}"
        base_cmd = [
            "ssh",
            "-p",
            str(port),
            "-o",
            "StrictHostKeyChecking=no",
            "-o",
            "UserKnownHostsFile=/dev/null",
            remote,
        ]
        if command:
            base_cmd.append(command)

        if password:
            if not shutil.which("sshpass"):
                raise AssertionError(
                    "Password provided but sshpass was not found. "
                    "Use SSH keys or install sshpass."
                )
            full_cmd = ["sshpass", "-p", password, *base_cmd]
        else:
            full_cmd = base_cmd

        result = subprocess.run(
            full_cmd,
            input=stdin_data,
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            raise AssertionError(
                "SSH execution failed with code "
                f"{result.returncode}: {result.stderr.strip()}"
            )
        return result.stdout

    @staticmethod
    def _to_bool(value: bool | str) -> bool:
        """Convert Robot string/bool values into bool."""
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in {"1", "true", "yes", "on"}
