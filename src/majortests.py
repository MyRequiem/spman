# majortests.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com/MyRequiem/spman
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Validate required directories, repository metadata, and package database."""

from __future__ import annotations

from pathlib import Path

from .history import History
from .maindata import MainData


class MajorTests:
    """Validator for required system paths and local repository metadata."""

    def __init__(self) -> None:
        """Initialize the validator with repository and config settings."""
        self.meta: MainData = MainData()
        self.repos: dict[str, str] = self.meta.get_repo_dict()
        self.spman_conf: dict[str, str] = self.meta.get_spman_conf()

    def start(self) -> None:
        """Run directory, metadata, and package database checks."""
        self.check_exists_dirs()
        self.check_exists_libs()
        self.check_exists_db()

    def check_exists_dirs(self) -> None:
        """Ensure required directories and the queue file exist."""
        repo_logs = {"REPOS_PATH", "LOGS_PATH"}

        for opt_name, raw_path in self.spman_conf.items():
            if not raw_path.startswith("/"):
                continue

            dir_path = Path(raw_path)
            dir_path.mkdir(parents=True, exist_ok=True)

            if opt_name in repo_logs:
                for repo in self.repos:
                    (dir_path / repo).mkdir(parents=True, exist_ok=True)

            if opt_name == "QUEUE_PATH":
                (dir_path / "queue").touch(exist_ok=True)

    def check_exists_libs(self) -> None:
        """Verify that metadata files exist for all enabled repositories."""
        repos_dir = Path(self.spman_conf["REPOS_PATH"])
        logs_dir = Path(self.spman_conf["LOGS_PATH"])

        for repo in self.repos:
            pkg_file = "SLACKBUILDS.TXT" if repo == "sbo" else "PACKAGES.TXT"
            pkg_exists = (repos_dir / repo / pkg_file).is_file()
            slack_all_exists = (
                (repos_dir / repo / f"ALL-{pkg_file}").is_file()
                if repo == "slack"
                else True
            )
            log_exists = (logs_dir / repo / "ChangeLog.txt").is_file()

            if not (pkg_exists and slack_all_exists and log_exists):
                clrs = self.meta.clrs
                error_msg = (
                    f"{clrs['lred']}Missing PACKAGES.TXT, SLACKBUILDS.TXT, "
                    "or ChangeLog.txt for one or more repositories.\n"
                    f"Run {clrs['cyan']}'spman -u'{clrs['lred']} or "
                    f"{clrs['cyan']}'spman --update'{clrs['lred']} to update "
                    f"repository metadata.{clrs['reset']}"
                )
                raise ValueError(error_msg)

    def check_exists_db(self) -> None:
        """Create the installed packages database if it does not exist."""
        db_path = Path(self.spman_conf["REPOS_PATH"]) / self.meta.pkg_db_name
        if not db_path.is_file():
            History().update_db(db_path)
