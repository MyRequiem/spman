# badlinks.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com/MyRequiem/spman
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Find broken symbolic links pointing to nonexistent files or directories."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from .maindata import MainData

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator


class BadLinks:
    """Scanner for broken symbolic links in a target directory."""

    def __init__(self, pathdir: str) -> None:
        """Initialize the scanner with the target directory path."""
        self.meta: MainData = MainData()
        self.target_dir: Path = Path(pathdir).expanduser().resolve()

    def start(self) -> None:
        """Validate the target directory and scan for broken symlinks."""
        if not self.target_dir.is_dir():
            clrs = self.meta.clrs
            error_msg = (
                f"Directory {clrs['lcyan']}{self.target_dir}{clrs['reset']} "
                "does not exist."
            )
            raise ValueError(error_msg)

        bad_links: list[tuple[Path, Path]] = [
            (entry, entry.readlink())
            for entry in self._wrap_progress(self._iter_entries())
            if entry.is_symlink() and not entry.exists()
        ]

        self.print_result(bad_links)

    def _iter_entries(self) -> Iterator[Path]:
        """Yield all files, directories, and symlinks inside target_dir."""
        for root, dirs, files in os.walk(self.target_dir, followlinks=False):
            root_path = Path(root)
            for name in (*dirs, *files):
                yield root_path / name

    @staticmethod
    def _wrap_progress(items: Iterable[Path]) -> Iterable[Path]:
        """Wrap an iterable with tqdm if installed, otherwise return as is."""
        try:
            from tqdm import tqdm
        except ImportError:
            return items

        return tqdm(items, leave=False, ncols=80, unit="")

    def print_result(self, bad_links: list[tuple[Path, Path]]) -> None:
        """Print the broken symlinks scan summary to the terminal."""
        clrs = self.meta.clrs
        err_count = len(bad_links)

        if err_count:
            print(
                f"{clrs['yellow']}Broken links in {self.target_dir}/: "
                f"{clrs['lred']}{err_count}{clrs['reset']}",
            )
            for link_path, target_path in bad_links:
                print(
                    f"{clrs['lcyan']}{link_path}{clrs['reset']} -> "
                    f"{clrs['red']}{target_path}{clrs['reset']}",
                )
        else:
            print(
                f"{clrs['green']}No broken links found in "
                f"{self.target_dir}/{clrs['reset']}",
            )
