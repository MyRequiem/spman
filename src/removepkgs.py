# removepkgs.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Remove installed system packages matching files in the current directory."""

from __future__ import annotations

import subprocess
from pathlib import Path

from .maindata import MainData

PKG_EXTENSIONS: tuple[str, ...] = (".tgz", ".txz", ".tbz", ".tlz")


class Removepkgs:
    """Remover for installed packages present in the current directory."""

    def __init__(self) -> None:
        """Initialize the package remover and scan the current directory."""
        self.meta: MainData = MainData()
        self.cwd: Path = Path.cwd()
        self.pkgs_in_dir: list[Path] = sorted(
            entry
            for entry in self.cwd.iterdir()
            if entry.is_file() and entry.suffix.lower() in PKG_EXTENSIONS
        )

    def start(self) -> None:
        """Check for package files in the current directory and remove them."""
        if not self.pkgs_in_dir:
            clrs = self.meta.clrs
            print(
                f"{clrs['lred']}Directory {clrs['cyan']}{self.cwd}"
                f"{clrs['lred']} does not contain any Slackware packages "
                f"to remove.{clrs['reset']}",
            )
            return

        self.removepkgs()

    def removepkgs(self) -> None:
        """Remove matching installed packages using /sbin/removepkg."""
        clrs = self.meta.clrs
        installed_dir = Path(self.meta.pkgs_installed_path)
        removed = 0
        not_removed: list[str] = []

        for pkg_file in self.pkgs_in_dir:
            pkg_full_name = pkg_file.stem
            pkg_log_path = installed_dir / pkg_full_name

            if pkg_log_path.is_file():
                subprocess.run(
                    ["/sbin/removepkg", str(pkg_log_path)],
                    check=False,
                )
                removed += 1
            else:
                not_removed.append(pkg_full_name)

        summary = (
            ("Packages for deletion:", len(self.pkgs_in_dir)),
            ("Removed:", removed),
        )
        max_len = max(len(label) for label, _ in summary) + 1
        print()
        for label, count in summary:
            print(f"{clrs['lgreen']}{label:<{max_len}}{clrs['reset']}{count}")

        if not_removed:
            print("Packages not found on the system:")
            for pkg_name in not_removed:
                print(f"{clrs['lred']}{pkg_name}{clrs['reset']}")
