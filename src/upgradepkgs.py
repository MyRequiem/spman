# upgradepkgs.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com/MyRequiem/spman
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Install or upgrade Slackware packages located in the current directory."""

from __future__ import annotations

import subprocess
from pathlib import Path

from .maindata import MainData

PKG_EXTENSIONS: tuple[str, ...] = (".tgz", ".txz", ".tbz", ".tlz")


class Upgradepkgs:
    """Installer and upgrader for packages in the current directory."""

    def __init__(self, only_new: bool) -> None:  # noqa: FBT001
        """Initialize the package upgrader and scan the current directory."""
        self.only_new: bool = only_new
        self.meta: MainData = MainData()
        self.cwd: Path = Path.cwd()
        self.pkgs_in_dir: list[Path] = sorted(
            entry
            for entry in self.cwd.iterdir()
            if entry.is_file() and entry.suffix.lower() in PKG_EXTENSIONS
        )

    def start(self) -> None:
        """Upgrade Slackware packages found in the current directory."""
        if not self.pkgs_in_dir:
            clrs = self.meta.clrs
            print(
                f"{clrs['lred']}Directory {clrs['cyan']}{self.cwd}"
                f"{clrs['lred']} does not contain any Slackware packages "
                f"to upgrade.{clrs['reset']}",
            )
            return

        self.upgradepkgs()

    def upgradepkgs(self) -> None:
        """Install or upgrade matching packages using /sbin/upgradepkg."""
        flags = (
            ["--install-new"]
            if self.only_new
            else ["--install-new", "--reinstall"]
        )

        for pkg_file in self.pkgs_in_dir:
            subprocess.run(
                ["/sbin/upgradepkg", *flags, str(pkg_file)],
                check=False,
            )
