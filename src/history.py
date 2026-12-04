# history.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""View or update the history of installed, upgraded, and removed packages."""

from __future__ import annotations

import shutil
from datetime import datetime, timezone
from pathlib import Path

from .maindata import MainData
from .pkgs import Pkgs


class History:
    """Tracker for installed, upgraded, and removed system packages."""

    def __init__(self, update: bool = False) -> None:  # noqa: FBT001, FBT002
        """Initialize the package history tracker."""
        self.update: bool = update
        self.meta: MainData = MainData()
        self.pkgs: Pkgs = Pkgs()
        self.spman_conf: dict[str, str] = self.meta.get_spman_conf()
        self.db_path: Path = (
            Path(self.spman_conf["REPOS_PATH"]) / self.meta.pkg_db_name
        )

    def start(self) -> None:
        """Update the package database or display installation history."""
        if self.update:
            self.update_db()
            clrs = self.meta.clrs
            print(
                f"{clrs['green']}Installed packages database has been "
                f"updated.{clrs['reset']}",
            )
            return

        if not self.db_path.is_file():
            error_msg = (
                f"Package database {self.db_path} not found. "
                "Run 'spman --history --update' first."
            )
            raise ValueError(error_msg)

        self.show_history()

    def update_db(self, db_path: str | Path = "") -> None:
        """Save the current list of installed packages to the database file."""
        target_path = Path(db_path) if db_path else self.db_path
        target_path.parent.mkdir(parents=True, exist_ok=True)

        if not db_path and target_path.is_file():
            backup_path = target_path.with_name(f"{target_path.name}~")
            shutil.copy2(target_path, backup_path)
            print(f"A backup was created: {backup_path}")

        timestamp = datetime.now(timezone.utc).strftime(
            "%d/%m/%Y %H:%M:%S UTC",
        )

        installed = sorted(self.pkgs.find_pkgs_on_system())

        lines = [f"Last database update: {timestamp}", *installed, ""]
        target_path.write_text("\n".join(lines), encoding="utf-8")

    def show_history(self) -> None:
        """Compare current system packages against the saved database."""
        raw_lines = self.db_path.read_text(encoding="utf-8").splitlines()
        header = raw_lines[0] if raw_lines else ""
        saved_pkgs = {line.strip() for line in raw_lines[1:] if line.strip()}
        current_pkgs = set(self.pkgs.find_pkgs_on_system())

        saved_map = self._map_by_name(saved_pkgs)
        current_map = self._map_by_name(current_pkgs)

        installed: list[tuple[str, str]] = []
        upgraded: list[tuple[str, str]] = []
        removed: list[tuple[str, str]] = []

        for name, full_pkg in sorted(current_map.items()):
            if name not in saved_map:
                installed.append((name, full_pkg))
            elif saved_map[name] != full_pkg:
                upgraded.append((name, f"{saved_map[name]} -> {full_pkg}"))

        for name, full_pkg in sorted(saved_map.items()):
            if name not in current_map:
                removed.append((name, full_pkg))

        self.print_result(header, installed, upgraded, removed)

    def _map_by_name(self, pkg_list: set[str]) -> dict[str, str]:
        """Map short package names to full package filenames."""
        return {
            self.pkgs.get_parts_pkg_name(pkg)[0]: pkg for pkg in pkg_list
        }

    def print_result(
        self,
        header: str,
        installed: list[tuple[str, str]],
        upgraded: list[tuple[str, str]],
        removed: list[tuple[str, str]],
    ) -> None:
        """Print formatted package history changes to the terminal."""
        clrs = self.meta.clrs
        if header:
            print(f"{clrs['yellow']}{header}{clrs['reset']}\n")

        if not (installed or upgraded or removed):
            print(
                f"{clrs['green']}No package changes since the last "
                f"database update.{clrs['reset']}",
            )
            return

        sections = (
            ("Installed packages:", "lgreen", installed),
            ("Upgraded packages:", "lcyan", upgraded),
            ("Removed packages:", "lred", removed),
        )

        for title, color, items in sections:
            if not items:
                continue

            max_len = max((len(item[0]) for item in items), default=0)
            print(f"{clrs['yellow']}{title}{clrs['reset']}")
            for short_name, details in items:
                padded_name = f"{short_name:<{max_len}}"
                print(
                    f"  {padded_name}  "
                    f"{clrs[color]}{details}{clrs['reset']}",
                )
            print()
