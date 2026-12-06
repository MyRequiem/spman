# update.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Update local PACKAGES.TXT, SLACKBUILDS.TXT, and ChangeLog.txt files."""

from __future__ import annotations

from difflib import unified_diff
from pathlib import Path

from .download import Download
from .maindata import MainData
from .utils import check_md5sum


class Update:
    """Updater for local repository metadata and ChangeLog files."""

    def __init__(self) -> None:
        """Initialize the repository updater with configuration settings."""
        self.meta: MainData = MainData()
        self.spman_conf: dict[str, str] = self.meta.get_spman_conf()

    def start(self) -> None:
        """Check and update metadata and logs for all enabled repositories."""
        clrs = self.meta.clrs
        repos = self.meta.get_repo_dict()
        repos_dir = Path(self.spman_conf["REPOS_PATH"])
        logs_dir = Path(self.spman_conf["LOGS_PATH"])

        for repo in sorted(repos):
            banner = "+" * 80
            print(
                f"\n{clrs['yellow']}{banner}\n"
                f"+ Update repository:{clrs['cyan']} {repo}{clrs['reset']}\n"
                f"{clrs['yellow']}{banner}{clrs['reset']}",
            )

            repo_txt = "SLACKBUILDS.TXT" if repo == "sbo" else "PACKAGES.TXT"
            log_txt = "ChangeLog.txt"

            dest_repo = repos_dir / repo
            dest_log = logs_dir / repo
            repo_file = dest_repo / repo_txt
            log_file = dest_log / log_txt

            repo_url, log_url, base_slack_url = self._build_urls(
                repo,
                repos[repo],
                repo_txt,
                log_txt,
            )

            repo_downloaded = self._ensure_file(
                repo_file,
                repo_url,
                dest_repo,
            )
            log_downloaded = self._ensure_file(
                log_file,
                log_url,
                dest_log,
            )

            if not repo_downloaded or not log_downloaded:
                self._sync_repo_updates(
                    repo,
                    repo_file,
                    repo_url,
                    dest_repo,
                    log_file,
                    log_url,
                    dest_log,
                )

            if repo == "slack":
                self._sync_slack_all_packages(
                    dest_repo,
                    repo_txt,
                    base_slack_url,
                )

        print()

    def _build_urls(
        self,
        repo: str,
        base_url: str,
        repo_txt: str,
        log_txt: str,
    ) -> tuple[str, str, str]:
        """Construct remote metadata and ChangeLog URLs for a repository."""
        os_version = self.spman_conf["OS_VERSION"]
        arch = "x86_64" if self.meta.arch == "x86_64" else "x86"

        if repo == "alienbob":
            return (
                f"{base_url}{os_version}/{arch}/{repo_txt}",
                f"{base_url}{log_txt}",
                "",
            )

        if repo == "multilib":
            return (
                f"{base_url}{os_version}/{repo_txt}",
                f"{base_url}{log_txt}",
                "",
            )

        if repo == "sbo":
            sbo_ver = (
                self.spman_conf["OS_LAST_RELEASE"]
                if os_version == "current"
                else os_version
            )
            return (
                f"{base_url}{sbo_ver}/{repo_txt}",
                f"{base_url}{sbo_ver}/{log_txt}",
                "",
            )

        arch_sl = "64" if self.meta.arch == "x86_64" else ""
        slack_base = f"{base_url}slackware{arch_sl}-{os_version}"
        dep_dir = (
            f"slackware{arch_sl}" if os_version == "current" else "patches"
        )
        return (
            f"{slack_base}/{dep_dir}/{repo_txt}",
            f"{slack_base}/{log_txt}",
            slack_base,
        )

    def _ensure_file(
        self,
        local_file: Path,
        remote_url: str,
        dest_dir: Path,
    ) -> bool:
        """Download remote_url into dest_dir if local_file does not exist."""
        if local_file.is_file():
            return False

        self.show_download_message(local_file.name)
        Download(remote_url, f"{dest_dir}/").start()
        return True

    def _sync_repo_updates(
        self,
        repo: str,
        repo_file: Path,
        repo_url: str,
        dest_repo: Path,
        log_file: Path,
        log_url: str,
        dest_log: Path,
    ) -> None:
        """Compare checksums and download updated metadata and ChangeLog."""
        clrs = self.meta.clrs
        print(
            f"{clrs['grey']}Comparison of remote and local logs"
            f"{clrs['reset']}",
        )

        repo_matches = check_md5sum(str(repo_file), repo_url)
        log_matches = check_md5sum(str(log_file), log_url)

        if repo_matches and log_matches:
            print(f"{clrs['grey']}No updates{clrs['reset']}")
            return

        if repo == "multilib":
            self.show_download_message(log_file.name)
            Download(log_url, f"{dest_log}/", remove_dest=True).start()
            self.download_and_show_diff(repo_file, repo_url, dest_repo)
        else:
            self.show_download_message(repo_file.name)
            Download(repo_url, f"{dest_repo}/", remove_dest=True).start()
            self.download_and_show_diff(log_file, log_url, dest_log)

    def _sync_slack_all_packages(
        self,
        dest_repo: Path,
        repo_txt: str,
        base_slack_url: str,
    ) -> None:
        """Download or update ALL-PACKAGES.TXT for the Slackware repository."""
        clrs = self.meta.clrs
        all_repo_txt = f"ALL-{repo_txt}"
        all_repo_file = dest_repo / all_repo_txt
        all_repo_url = f"{base_slack_url}/{repo_txt}"

        if not all_repo_file.is_file() or not check_md5sum(
            str(all_repo_file),
            all_repo_url,
        ):
            print(
                f"{clrs['grey']}Downloading {repo_txt} for full repository"
                f"{clrs['reset']}",
            )
            Download(
                all_repo_url,
                f"{dest_repo}/",
                remove_dest=True,
                new_file_name=all_repo_txt,
            ).start()

    def download_and_show_diff(
        self,
        file_path: Path,
        remote_url: str,
        dest_dir: Path,
    ) -> None:
        """Download an updated file and print its unified diff."""
        old_file = file_path.with_name(f"{file_path.name}_old")
        try:
            file_path.replace(old_file)
        except FileNotFoundError:
            return

        self.show_download_message(file_path.name)
        Download(remote_url, f"{dest_dir}/", remove_dest=True).start()
        if not file_path.is_file():
            old_file.unlink(missing_ok=True)
            return

        clrs = self.meta.clrs
        print(f"\n{clrs['lmagenta']}Diff:{clrs['reset']}")
        is_multilib = "multilib" in file_path.parts

        with (
            old_file.open(encoding="utf-8", errors="replace") as file_old,
            file_path.open(encoding="utf-8", errors="replace") as file_new,
        ):
            diff = unified_diff(
                file_old.readlines(),
                file_new.readlines(),
                fromfile="file_old",
                tofile="file_new",
                n=0,
            )
            for line in diff:
                if line.startswith(("+++", "---")):
                    continue

                if is_multilib:
                    if "PACKAGE NAME:" in line:
                        color = "red" if line.startswith("-") else "green"
                        print(
                            f"{clrs[color]}{line}{clrs['reset']}",
                            end="",
                        )
                elif line.startswith("+"):
                    print(
                        f"{clrs['green']}{line}{clrs['reset']}",
                        end="",
                    )

        old_file.unlink(missing_ok=True)

    def show_download_message(self, message: str) -> None:
        """Print a grey status line indicating a file download."""
        clrs = self.meta.clrs
        print(f"{clrs['grey']}Downloading {message}{clrs['reset']}")
