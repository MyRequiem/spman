# queue.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Manage build and installation queue for the 'sbo' repository."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .downloadpkg import DownloadPkg
from .getrepodata import GetRepoData
from .maindata import MainData


class Queue:
    """Queue manager for SlackBuilds.org ('sbo') packages."""

    def __init__(self) -> None:
        """Initialize the queue manager with config settings and queue file."""
        self.meta: MainData = MainData()
        self.spman_conf: dict[str, str] = self.meta.get_spman_conf()
        self.queue_file: Path = (
            Path(self.spman_conf["QUEUE_PATH"]) / "queue"
        )
        self.queue_list: list[str] = self.get_queue_list()

    def clear(self) -> None:
        """Clear all packages from the queue file."""
        self.queue_file.write_text("", encoding="utf-8")
        self.queue_list.clear()
        self.print_empty_queue()

    def show(self) -> None:
        """Print all packages currently in the queue."""
        if not self.queue_list:
            self.print_empty_queue()
            return

        clrs = self.meta.clrs
        for pkg in self.queue_list:
            print(f"{clrs['green']}{pkg}{clrs['reset']}")

    def add(self, pkgs: list[str]) -> None:
        """Validate and append package names to the queue."""
        self.check_exists_pkgs(pkgs)

        with self.queue_file.open("a", encoding="utf-8") as qfile:
            for pkg in pkgs:
                if pkg not in self.queue_list:
                    qfile.write(f"{pkg}\n")
                    self.queue_list.append(pkg)
                    self.print_message(
                        pkg,
                        pkgs,
                        "added to the queue",
                        ("grey", "green"),
                    )
                else:
                    self.print_message(
                        pkg,
                        pkgs,
                        "is already in the queue",
                        ("grey", "red"),
                    )

    def remove(self, pkgs: list[str]) -> None:
        """Remove specified package names from the queue."""
        if not self.queue_list:
            self.print_empty_queue()
            return

        modified = False
        for pkg in pkgs:
            if pkg not in self.queue_list:
                self.print_message(
                    pkg,
                    pkgs,
                    "is not in the queue",
                    ("red", "lcyan"),
                )
            else:
                self.queue_list.remove(pkg)
                modified = True
                self.print_message(
                    pkg,
                    pkgs,
                    "removed from the queue",
                    ("grey", "lcyan"),
                )

        if modified:
            content = "\n".join(self.queue_list)
            self.queue_file.write_text(
                f"{content}\n" if content else "",
                encoding="utf-8",
            )

    def install(self) -> None:
        """Download, build, and install all packages in the queue."""
        if not self.queue_list:
            self.print_empty_queue()
            return

        pkg_type = self.spman_conf["PKGTYPE"]
        output_dir = Path(self.spman_conf["OUTPUT_PATH"])
        build_dir = Path(self.spman_conf["BUILD_PATH"])
        build_env = {
            **os.environ,
            "PKGTYPE": pkg_type,
            "OUTPUT": str(output_dir),
        }

        for pkg in self.queue_list:
            DownloadPkg("--src", "sbo", [pkg]).start()

            slackbuild_dir = build_dir / pkg
            if not slackbuild_dir.is_dir():
                continue

            proc = subprocess.run(
                ["/bin/sh", f"{pkg}.SlackBuild"],
                cwd=slackbuild_dir,
                env=build_env,
                check=False,
            )
            if proc.returncode != 0:
                banner = "!" * 80
                resp = input(
                    f"\n{banner}\nPackage {pkg}: build error. "
                    "Continue? (y/n): ",
                )
                if resp.strip().lower() != "y":
                    error_msg = f"Build aborted on package '{pkg}'."
                    raise ValueError(error_msg)
                continue

            built_pkgs = sorted(output_dir.glob(f"{pkg}-*.{pkg_type}"))
            if built_pkgs:
                subprocess.run(
                    [
                        "/sbin/upgradepkg",
                        "--install-new",
                        "--reinstall",
                        *(str(path) for path in built_pkgs),
                    ],
                    check=False,
                )

    def get_queue_list(self) -> list[str]:
        """Read and return the list of queued package names."""
        if not self.queue_file.is_file():
            return []

        with self.queue_file.open(encoding="utf-8") as qfile:
            return [clean for line in qfile if (clean := line.strip())]

    def print_empty_queue(self) -> None:
        """Print a message indicating that the queue is empty."""
        clrs = self.meta.clrs
        print(f"{clrs['grey']}Queue is empty{clrs['reset']}")

    def check_exists_pkgs(self, pkgs: list[str]) -> None:
        """Verify that all requested packages exist in the 'sbo' repository."""
        clrs = self.meta.clrs
        repodata = GetRepoData("sbo").start()

        for pkg in pkgs:
            if pkg not in repodata["pkgs"]:
                error_msg = (
                    f"Package {clrs['lcyan']}'{pkg}'{clrs['reset']} "
                    f"was not found in the {clrs['yellow']}'sbo'"
                    f"{clrs['reset']} repository."
                )
                raise ValueError(error_msg)

    def print_message(
        self,
        pkg: str,
        pkgs: list[str],
        message: str,
        colors: tuple[str, str],
    ) -> None:
        """Print a padded status message for a queue operation."""
        clrs = self.meta.clrs
        max_len = max((len(name) for name in pkgs), default=0)
        padded_pkg = f"{pkg:<{max_len}}"
        print(
            f"{clrs[colors[0]]}Package "
            f"{clrs[colors[1]]}{padded_pkg} "
            f"{clrs[colors[0]]}{message}{clrs['reset']}",
        )
