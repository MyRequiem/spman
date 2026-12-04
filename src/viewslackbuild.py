# viewslackbuild.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com/MyRequiem/spman
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""View README, slack-desc, doinst.sh, and .SlackBuild files from SBo."""

from __future__ import annotations

from pydoc import pager

import requests

from .getrepodata import GetRepoData
from .maindata import MainData


class ViewSlackBuild:
    """Interactive viewer for SlackBuild files in the 'sbo' repository."""

    def __init__(self, pkg_name: str) -> None:
        """Initialize the SlackBuild file viewer for a package."""
        self.meta: MainData = MainData()
        self.pkg_name: str = pkg_name

    def start(self) -> None:
        """Fetch file list for the package and prompt user to view files."""
        clrs = self.meta.clrs
        sbo_data = GetRepoData("sbo").start()

        if self.pkg_name not in sbo_data["pkgs"]:
            error_msg = (
                f"Package {clrs['lcyan']}'{self.pkg_name}'{clrs['reset']} "
                f"was not found in the {clrs['yellow']}'sbo'"
                f"{clrs['reset']} repository."
            )
            raise ValueError(error_msg)

        pkg_data = sbo_data["pkgs"][self.pkg_name]
        category: str = pkg_data[1]
        file_list: list[str] = pkg_data[6]

        spman_conf = self.meta.get_spman_conf()
        os_version = spman_conf["OS_VERSION"]
        if os_version == "current":
            os_version = spman_conf["OS_LAST_RELEASE"]

        base_sbo = self.meta.get_repo_dict()["sbo"].replace(
            "http://",
            "https://",
        )
        url = f"{base_sbo}{os_version}/{category}/{self.pkg_name}/"

        print(
            f"{clrs['lcyan']}{category.capitalize()} > {self.pkg_name}\n"
            f"{clrs['yellow']}URL: {clrs['grey']}{url}{clrs['reset']}",
        )

        for idx, file_name in enumerate(file_list, start=1):
            print(
                f"  {idx} {clrs['cyan']}{file_name}{clrs['reset']}",
            )

        self._prompt_loop(url, file_list)

    def _prompt_loop(self, base_url: str, file_list: list[str]) -> None:
        """Prompt user to select a file number to view in the pager."""
        clrs = self.meta.clrs
        prompt = (
            f"{clrs['lyellow']}Your choice "
            f"{clrs['grey']}({clrs['lred']}q{clrs['grey']}uit)"
            f"{clrs['reset']}: "
        )

        while True:
            try:
                choice = input(prompt).strip()
            except (EOFError, KeyboardInterrupt):
                print()
                return

            if choice.lower() == "q":
                return

            if choice.isdigit():
                index = int(choice)
                if 1 <= index <= len(file_list):
                    self.show_file(f"{base_url}{file_list[index - 1]}")

    def show_file(self, url: str) -> None:
        """Download file content and display it using the system pager."""
        try:
            response = requests.get(url, timeout=15)
            response.raise_for_status()
        except requests.RequestException as err:
            clrs = self.meta.clrs
            print(
                f"{clrs['lred']}Failed to fetch {url}: {err}{clrs['reset']}",
            )
            return

        response.encoding = response.encoding or "utf-8"
        pager(response.text)
