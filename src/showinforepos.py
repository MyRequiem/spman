# showinforepos.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com/MyRequiem/spman
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Display summary information for all enabled repositories."""

from __future__ import annotations

from .getrepodata import GetRepoData
from .maindata import MainData


class ShowInfoRepos:
    """Display metadata and statistics for all enabled repositories."""

    def __init__(self) -> None:
        """Initialize the repository info viewer."""
        self.meta: MainData = MainData()

    def start(self) -> None:
        """Fetch and display information for each enabled repository."""
        clrs = self.meta.clrs
        repos = self.meta.get_repo_dict()

        for repo in sorted(repos):
            rdata = GetRepoData(repo).start()
            print(
                f"\nRepository: {clrs['lyellow']}{repo}{clrs['reset']}",
            )

            options: list[tuple[str, object]] = [
                ("URL:", repos[repo]),
                ("Last update:", rdata["lupd"]),
                ("Total packages:", rdata["numpkgs"]),
            ]
            if rdata["comp"]:
                options.extend(
                    [
                        ("Compressed packages:", rdata["comp"]),
                        ("Uncompressed packages:", rdata["uncomp"]),
                    ],
                )

            max_len = max(len(label) for label, _ in options) + 1
            for label, value in options:
                print(
                    f"{clrs['yellow']}{label:<{max_len}}"
                    f"{clrs['cyan']}{value}{clrs['reset']}",
                )

        print()
