# findnewconfigs.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Find all '*.new' configuration files in /etc and /usr/share."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from .maindata import MainData

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator


class FindNewConfigs:
    """Scanner for '*.new' configuration files on the system."""

    def __init__(self) -> None:
        """Initialize the scanner with metadata and search directories."""
        self.meta: MainData = MainData()
        self.search_dirs: tuple[Path, ...] = (
            Path("/etc"),
            Path("/usr/share"),
        )
        self.new_configs: list[Path] = []

    def start(self) -> None:
        """Scan target directories for '*.new' files and print results."""
        self.new_configs = sorted(
            file_path
            for file_path in self._wrap_progress(self._iter_files())
            if file_path.suffix == ".new"
            and file_path.name != "titletoc.new"
            and file_path.is_file()
        )

        self.print_new_configs()

    def _iter_files(self) -> Iterator[Path]:
        """Yield all file paths across search directories."""
        for base_dir in self.search_dirs:
            if not base_dir.is_dir():
                continue

            for root, _, files in os.walk(base_dir):
                root_path = Path(root)
                for filename in files:
                    yield root_path / filename

    @staticmethod
    def _wrap_progress(items: Iterable[Path]) -> Iterable[Path]:
        """Wrap an iterable with tqdm if installed, otherwise return as is."""
        try:
            from tqdm import tqdm
        except ImportError:
            return items

        return tqdm(items, leave=False, ncols=80, unit="")

    def print_new_configs(self) -> None:
        """Print the list of discovered '*.new' configuration files."""
        clrs = self.meta.clrs

        if not self.new_configs:
            print(
                f"{clrs['green']}No *.new configuration files found."
                f"{clrs['reset']}",
            )
            return

        print(
            f"{clrs['yellow']}Found *.new configuration files:"
            f"{clrs['reset']}",
        )
        for config_path in self.new_configs:
            print(f"{clrs['grey']}{config_path}{clrs['reset']}")
