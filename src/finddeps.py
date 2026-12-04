# finddeps.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com/MyRequiem/spman
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Resolve and display the full dependency tree for an SBo package."""

from __future__ import annotations

from .getrepodata import GetRepoData
from .maindata import MainData
from .pkgs import Pkgs


class FindDeps:
    """Resolver for recursive package dependencies in the SBo repository."""

    def __init__(self) -> None:
        """Initialize the resolver with metadata and SBo repository data."""
        self.meta: MainData = MainData()
        self.sbo_data: dict[str, dict[str, list[str]]] = GetRepoData(
            "sbo",
        ).start()
        self.deps: list[str] = []

    def start(self, pkgname: str) -> None:
        """Find and print all dependencies for the target SBo package."""
        clrs = self.meta.clrs
        pkgs_map = self.sbo_data["pkgs"]

        if pkgname not in pkgs_map:
            error_msg = (
                f"Package {clrs['lcyan']}{pkgname}{clrs['reset']} "
                "was not found in the 'sbo' repository."
            )
            raise ValueError(error_msg)

        visited: set[str] = {pkgname}
        self._collect_deps(pkgname, visited)

        if not self.deps:
            print(
                f"Package {clrs['cyan']}{pkgname}{clrs['reset']} "
                "has no dependencies.",
            )
            return

        self.print_deps_list()

    def _collect_deps(self, pkgname: str, visited: set[str]) -> None:
        """Recursively collect dependencies in build order (post-order DFS)."""
        pkgs_map = self.sbo_data["pkgs"]
        if pkgname not in pkgs_map:
            return

        for dep in pkgs_map[pkgname][4]:
            if dep not in visited:
                visited.add(dep)
                self._collect_deps(dep, visited)
                self.deps.append(dep)

    def print_deps_list(self) -> None:
        """Print resolved dependencies highlighting installed packages."""
        clrs = self.meta.clrs
        pkgs = Pkgs()

        for idx, dep in enumerate(self.deps, start=1):
            color = "lgreen" if pkgs.find_pkgs_on_system(dep) else "lred"
            prefix = f"{idx}.".ljust(4)
            print(f"{prefix}{clrs[color]}{dep}{clrs['reset']}")
