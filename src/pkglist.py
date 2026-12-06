# pkglist.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com/MyRequiem/spman
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Display the complete list of packages available in a repository."""

from __future__ import annotations

from .getrepodata import GetRepoData
from .maindata import MainData
from .pkgs import Pkgs


class PkgList:
    """Display packages available in a specific repository."""

    def __init__(
        self,
        repo: str,
        only_installed: bool,  # noqa: FBT001
    ) -> None:
        """Initialize the package list viewer."""
        self.repo: str = repo
        self.only_installed: bool = only_installed
        self.meta: MainData = MainData()
        self.pkgs: Pkgs = Pkgs()
        self.installed_count: int = 0

    def start(self) -> None:
        """Fetch repository package list and display matching entries."""
        clrs = self.meta.clrs
        rdata = GetRepoData(self.repo).start()
        installed_map: dict[str, str] = {
            self.pkgs.get_parts_pkg_name(full_pkg)[0]: full_pkg
            for full_pkg in self.pkgs.find_pkgs_on_system()
        }
        repo_tags: dict[str, str] = {
            "sbo": "_SBo",
            "alienbob": "alien",
        }
        required_tag = repo_tags.get(self.repo, "")

        for pkg in sorted(rdata["pkgs"]):
            full_pkg_name = installed_map.get(pkg, "")
            is_repo_match = bool(full_pkg_name) and full_pkg_name.endswith(
                required_tag,
            )

            if is_repo_match:
                ver_info = "-".join(full_pkg_name.split("-")[-3:])
                print(
                    f"{clrs['lgreen']}{pkg}"
                    f"{clrs['grey']}-{ver_info}{clrs['reset']}",
                )
                self.installed_count += 1
            elif not self.only_installed:
                print(pkg)

        print(
            f"{clrs['lyellow']}Total packages in the repository:"
            f"{clrs['reset']} {rdata['numpkgs']}",
        )
        print(
            f"{clrs['lgreen']}Installed:{clrs['reset']} "
            f"{self.installed_count}",
        )
