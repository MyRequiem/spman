# repolist.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com/MyRequiem/spman
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Display enabled and disabled repositories from the repo-list config."""

from __future__ import annotations

from pathlib import Path

from .maindata import MainData


def show_repo_list() -> None:
    """Print repositories from repo-list highlighted by enabled status."""
    meta = MainData()
    clrs = meta.clrs
    config_file = Path(meta.configs_path) / "repo-list"

    with config_file.open(encoding="utf-8") as config:
        for raw_line in config:
            clean_line = raw_line.strip()
            if "://" not in clean_line:
                continue

            is_disabled = clean_line.startswith("#")
            color = "red" if is_disabled else "green"
            display_line = (
                clean_line.lstrip("#").lstrip() if is_disabled else clean_line
            )
            print(f"{clrs[color]}{display_line}{clrs['reset']}")
