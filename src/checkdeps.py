# checkdeps.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Scan system packages for binary dependency issues using sbbdep or ldd."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

from .maindata import MainData
from .pkgs import Pkgs

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence

ELF_MAGIC = b"\x7fELF"
TMP_DIR = Path(tempfile.gettempdir())
SBBDEP_LOG = TMP_DIR / "sbbcheck.log"
LDD_LOG = TMP_DIR / "ldd.log"

SCAN_DIRS: tuple[Path, ...] = (
    Path("/bin"),
    Path("/sbin"),
    Path("/lib"),
    Path("/lib64"),
    Path("/usr/bin"),
    Path("/usr/sbin"),
    Path("/usr/lib"),
    Path("/usr/lib64"),
    Path("/usr/local/bin"),
    Path("/usr/local/sbin"),
    Path("/usr/local/lib"),
    Path("/usr/local/lib64"),
    Path("/opt"),
)


class CheckDeps:
    """Scanner for binary dependency problems in system packages."""

    def __init__(self, tool: str) -> None:
        """Initialize the dependency scanner with the selected tool flag."""
        self.tool: str = tool
        self.meta: MainData = MainData()
        self.pkgs: Pkgs = Pkgs()

    def start(self) -> None:
        """Validate tool availability and run the selected dependency check."""
        if self.tool == "--sbbdep":
            sbbdep_bin = shutil.which("sbbdep")
            if not sbbdep_bin or not self.pkgs.find_pkgs_on_system("sbbdep"):
                clrs = self.meta.clrs
                error_msg = (
                    f"You need to install the {clrs['lcyan']}'sbbdep'"
                    f"{clrs['reset']} package from the 'sbo' repository:\n"
                    "  # spman --update\n"
                    "  # spman --queue --clear\n"
                    "  # spman --queue --add sbbdep\n"
                    "  # spman --queue --install"
                )
                raise ValueError(error_msg)

            self.run_sbbdep(sbbdep_bin)
        else:
            ldd_bin = shutil.which("ldd")
            if not ldd_bin:
                error_msg = "'ldd' utility was not found in PATH."
                raise ValueError(error_msg)

            self.run_ldd(ldd_bin)

    def run_sbbdep(self, sbbdep_bin: str) -> None:
        """Check installed packages for broken dependencies using sbbdep."""
        # Update sbbdep SQLite database before scanning packages.
        subprocess.run([sbbdep_bin], check=False)

        clrs = self.meta.clrs
        broken_pkgs = 0
        SBBDEP_LOG.parent.mkdir(parents=True, exist_ok=True)

        with SBBDEP_LOG.open("w", encoding="utf-8") as log_file:
            for idx, pkg in enumerate(
                self.pkgs.find_pkgs_on_system(),
                start=1,
            ):
                pkg_name = self.pkgs.get_parts_pkg_name(pkg)[0]
                prefix = f"{idx}.".ljust(6)
                print(
                    f"{prefix}{clrs['yellow']}Checking "
                    f"{clrs['lmagenta']}{pkg_name}{clrs['reset']}",
                    end="",
                )

                pkg_path = Path(self.meta.pkgs_installed_path) / pkg
                errors = self.get_error_lines(
                    [sbbdep_bin, "--ldd", str(pkg_path)],
                )

                if errors:
                    broken_pkgs += 1
                    self.print_status("Error", "red", pkg_name)
                    self._write_log_block(log_file, pkg_name, errors)
                else:
                    self.print_status("Ok", "green", pkg_name)

        self._print_summary(broken_pkgs, "package(s)", "sbbdep", SBBDEP_LOG)

    def run_ldd(self, ldd_bin: str) -> None:
        """Check system ELF binaries and shared libraries using ldd."""
        clrs = self.meta.clrs
        broken_files = 0
        LDD_LOG.parent.mkdir(parents=True, exist_ok=True)

        with LDD_LOG.open("w", encoding="utf-8") as log_file:
            for idx, file_path in enumerate(
                self._wrap_progress(self._iter_elf_files()),
                start=1,
            ):
                errors = self.get_error_lines([ldd_bin, str(file_path)])
                color = "red" if errors else "reset"
                prefix = f"{idx}.".ljust(9)
                print(
                    f"{prefix}{clrs[color]}{file_path}{clrs['reset']}",
                )

                if errors:
                    broken_files += 1
                    self._write_log_block(log_file, str(file_path), errors)

        self._print_summary(broken_files, "file(s)", "ldd", LDD_LOG)

    def _iter_elf_files(self) -> Iterator[Path]:
        """Yield non-symlink ELF binaries and libraries in system dirs."""
        for base_dir in SCAN_DIRS:
            if not base_dir.is_dir():
                continue

            for root, dirs, files in os.walk(base_dir):
                if base_dir == Path("/lib"):
                    for skip_dir in ("modules", "firmware"):
                        if skip_dir in dirs:
                            dirs.remove(skip_dir)

                root_path = Path(root)
                for filename in files:
                    file_path = root_path / filename
                    if self.is_elf_binary(file_path):
                        yield file_path

    @staticmethod
    def _wrap_progress(items: Iterable[Path]) -> Iterable[Path]:
        """Wrap an iterable with tqdm if installed, otherwise return as is."""
        try:
            from tqdm import tqdm
        except ImportError:
            return items

        return tqdm(items, leave=False, ncols=80, unit="")

    def get_error_lines(self, command: Sequence[str]) -> list[str]:
        """Execute dependency check command and return matching error lines."""
        proc = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )

        no_ver = "no version information"
        errors: list[str] = []

        for raw_line in proc.stdout.splitlines():
            line = raw_line.strip()
            if self.tool == "--sbbdep":
                if (
                    "can not read file:" in line
                    or no_ver in line
                    or line.startswith("for /")
                ):
                    errors.append(line)
            elif "not found" in line or no_ver in line:
                errors.append(line)

        return errors

    def _write_log_block(
        self,
        log_file: object,
        header: str,
        errors: list[str],
    ) -> None:
        """Print error details to terminal and write a block to log file."""
        # Type narrowing via hasattr/write protocol keeps imports lightweight.
        underline = "-" * (len(header) + 1)
        lines = [header, underline, *errors, ""]
        log_file.write("\n".join(lines) + "\n")  # type: ignore[attr-defined]
        for line in errors:
            self.print_error_string(line)

    def print_error_string(self, line: str) -> None:
        """Print a single indented dependency error line."""
        clrs = self.meta.clrs
        print(f"{' ' * 8}{clrs['red']}{line}{clrs['reset']}")

    def print_status(
        self,
        status: str,
        color: str,
        pkg_name: str,
    ) -> None:
        """Print right-aligned check status for a package."""
        clrs = self.meta.clrs
        pad = max(1, 50 - (len(pkg_name) + 15))
        print(f"{' ' * pad}{clrs[color]}{status}{clrs['reset']}")

    def _print_summary(
        self,
        broken_count: int,
        target_label: str,
        tool_name: str,
        log_path: Path,
    ) -> None:
        """Print the final dependency scan summary."""
        clrs = self.meta.clrs
        if broken_count:
            print(
                f"\n{clrs['red']}{broken_count} {target_label} have "
                f"dependency problems.{clrs['reset']}",
            )
            print(
                f"Log file: {clrs['grey']}{log_path}{clrs['reset']}\n",
            )
        else:
            print(
                f"\n{clrs['green']}No dependency problems found by "
                f"{tool_name}.{clrs['reset']}\n",
            )

    @staticmethod
    def is_elf_binary(file_path: Path) -> bool:
        """Return True if file_path is a regular ELF binary or library."""
        if file_path.is_symlink() or not file_path.is_file():
            return False

        try:
            with file_path.open("rb") as fobj:
                return fobj.read(4) == ELF_MAGIC
        except OSError:
            return False
