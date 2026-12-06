# findpkg.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com/MyRequiem/spman
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Search for packages across all enabled repositories and display info."""

from __future__ import annotations

from typing import Any

from .getrepodata import GetRepoData
from .maindata import MainData


class FindPkg:
    """Searcher for packages in enabled repositories."""

    def __init__(
        self,
        strict: bool,  # noqa: FBT001
        pkgname: str,
    ) -> None:
        """Initialize the package searcher with match mode and query."""
        self.meta: MainData = MainData()
        self.repos: dict[str, str] = self.meta.get_repo_dict()
        self.strict: bool = strict
        self.pattern: str = pkgname
        self.current_repo: str = ""

    def start(self) -> None:
        """Search all enabled repositories and display matching packages."""
        found = False
        search_query = self.pattern if self.strict else self.pattern.lower()

        for repo in sorted(self.repos):
            repo_data: dict[str, Any] = GetRepoData(repo).start()
            pkgs_map: dict[str, list[Any]] = repo_data["pkgs"]
            self.current_repo = repo

            if self.strict:
                if search_query in pkgs_map:
                    self.print_info(pkgs_map, search_query)
                    found = True
            else:
                for pkg_name in pkgs_map:
                    if search_query in pkg_name.lower():
                        self.print_info(pkgs_map, pkg_name)
                        found = True

        if not found:
            clrs = self.meta.clrs
            print(
                f"Package {clrs['lcyan']}'{self.pattern}'{clrs['reset']} "
                "not found.",
            )

    def print_info(self, pkg_dict: dict[str, list[Any]], pkgname: str) -> None:
        """Display detailed metadata for a single matched package."""
        clrs = self.meta.clrs
        pkg_data = pkg_dict[pkgname]
        is_sbo = self.current_repo == "sbo"

        self.print_data("Package name:", pkgname, "yellow")
        self.print_data("Repository:", self.current_repo, "lcyan")

        version = str(pkg_data[0] if is_sbo else pkg_data[0][1])
        if self.current_repo == "slack":
            version = (
                f"{version} {clrs['grey']}"
                f"(tag: {pkg_data[0][3]}){clrs['reset']}"
            )

        self.print_data("Version:", version)

        if pkg_data[1] and self.current_repo != "alienbob":
            self.print_data("Location:", str(pkg_data[1]))

        if not is_sbo:
            self.print_data("Compressed size:", str(pkg_data[2]))
            self.print_data("Uncompressed size:", str(pkg_data[3]))

        if is_sbo or self.current_repo == "alienbob":
            deps = ", ".join(pkg_data[4]) or "---"
            self.print_data("Package dependencies:", deps, "grey")

        print("Description:")
        for line in pkg_data[5]:
            print(f"{clrs['green']}{line}{clrs['reset']}")
        print()

    def print_data(
        self,
        label: str,
        value: str,
        color: str = "reset",
    ) -> None:
        """Print a single aligned key-value metadata row."""
        clrs = self.meta.clrs
        print(f"{label:<23}{clrs[color]}{value}{clrs['reset']}")
