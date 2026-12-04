# checkhealth.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Check the integrity of installed system packages."""

from __future__ import annotations

from collections.abc import Iterable
from itertools import islice
from pathlib import Path

from .maindata import MainData
from .pkgs import Pkgs


class CheckHealth:
    """Validator for files belonging to installed system packages."""

    def __init__(self) -> None:
        """Initialize the health checker with installed packages list."""
        self.meta: MainData = MainData()
        self.pkgs: Pkgs = Pkgs()
        self.installed_pkgs: list[str] = self.pkgs.find_pkgs_on_system()
        self.blacklist: set[str] = set(self.meta.get_blacklist())
        self.missing_files: int = 0
        self.checked_files: int = 0
        self.broken_packages: int = 0
        self.current_pkg: str = ""

    def start(self) -> None:
        """Scan installed package logs and verify all tracked files exist."""
        pkgs_dir = Path(self.meta.pkgs_installed_path)

        for pkg_name in self._wrap_progress(self.installed_pkgs):
            short_name = self.pkgs.get_parts_pkg_name(pkg_name)[0]
            if short_name in self.blacklist:
                continue

            pkg_log = pkgs_dir / pkg_name
            with pkg_log.open(encoding="utf-8", errors="replace") as pkg_file:
                for raw_line in islice(pkg_file, 19, None):
                    self.check_file_exists(raw_line.strip(), pkg_name)

        self.show_result()

    @staticmethod
    def _wrap_progress(items: Iterable[str]) -> Iterable[str]:
        """Wrap an iterable with tqdm if installed, otherwise return as is."""
        try:
            from tqdm import tqdm
        except ImportError:
            return items

        return tqdm(items, leave=False, ncols=80, unit="")

    def check_file_exists(self, rel_path: str, pkg_name: str) -> None:
        """Verify that a single file entry from package log exists on disk."""
        skip_prefixes = ("FILE LIST", "dev/", "install/")
        skip_suffixes = ("/", ".new")
        skip_parts = ("/incoming/", "/autostart/", "/ca-certificates/mozilla/")

        if (
            not rel_path
            or rel_path.startswith(skip_prefixes)
            or rel_path.endswith(skip_suffixes)
            or any(part in rel_path for part in skip_parts)
        ):
            return

        self.checked_files += 1
        target_path = Path("/") / rel_path

        if not target_path.exists() and not target_path.is_symlink():
            clrs = self.meta.clrs
            self.missing_files += 1
            if self.current_pkg != pkg_name:
                print(
                    f"\n{clrs['yellow']}Package: "
                    f"{clrs['cyan']}{pkg_name}{clrs['reset']}",
                )
                self.current_pkg = pkg_name
                self.broken_packages += 1

            print(f"\t{clrs['red']}{target_path}{clrs['reset']}")

    def show_result(self) -> None:
        """Display the final system package health summary table."""
        clrs = self.meta.clrs
        raw_health = (
            100.0 - (self.missing_files * 100.0 / self.checked_files)
            if self.checked_files
            else 100.0
        )
        health_pct = int(raw_health * 100) / 100
        if self.missing_files > 0 and health_pct >= 100.0:
            health_pct = 99.99

        if health_pct > 95:
            color = "green"
        elif health_pct > 70:
            color = "yellow"
        else:
            color = "red"

        border = f"|{'-' * 79}"
        rows = (
            ("Total packages:", str(len(self.installed_pkgs))),
            ("Broken packages:", str(self.broken_packages)),
            ("Checked files:", f"{self.checked_files:,}"),
            ("Missing files:", str(self.missing_files)),
            (
                "Total health:",
                f"{clrs[color]}{health_pct:.2f}%{clrs['reset']}",
            ),
        )

        print(border)
        for label, value in rows:
            print(f"| {label:<20} {value}")
        print(border)
