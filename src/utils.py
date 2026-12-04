# utils.py file is part of spman
#
# spman - Slackware package manager
# Home page: https://github.com/MyRequiem/spman
#
# Copyright (c) 2016-2026 Vladimir MyRequiem Astrakhan, Russia
# <mrvladislavovich@gmail.com>
# All rights reserved
# See LICENSE for details.

"""Shared utility helpers for file traversal, HTTP checks, and MD5 hashing."""

from __future__ import annotations

import os
import time
from collections.abc import Iterable
from hashlib import md5
from pathlib import Path
from typing import TypeVar

import requests

from .maindata import MainData

T = TypeVar("T")

def get_all_files(pathdir: str) -> list[str]:
    """Return a list of absolute paths for all files in a directory tree."""
    try:
        from tqdm import tqdm
    except ImportError:

        def tqdm(
            iterable: Iterable[T] | None = None,
            *args: object,  # noqa: ARG001
            **kwargs: object,  # noqa: ARG001
        ) -> Iterable[T] | None:
            """Return the iterable directly if tqdm is not installed."""
            return iterable

    allfiles: list[str] = []
    for root, _, files in tqdm(
        os.walk(pathdir),
        leave=False,
        ncols=80,
        unit="",
    ):
        allfiles.extend(str(Path(root) / fl) for fl in files)

    return allfiles

def error_open_mess(url: str) -> None:
    """Display an error message when a URL cannot be opened."""
    clrs = MainData().clrs
    print(
        f"{clrs['lred']}Can not open URL: "
        f"{clrs['lblue']}{url}{clrs['reset']}",
    )

def url_is_alive(url: str) -> requests.Response | bool:
    """Check if the given URL is reachable and return the response object."""
    try:
        time.sleep(0.5)
        user_agent_type = MainData().get_spman_conf()["USER_AGENT_TYPE"]

        if user_agent_type == "curl":
            agent = "curl/8.17.0"
            accept = "*/*"
        elif user_agent_type == "wget":
            agent = "Wget/1.25.0 (linux-gnu)"
            accept = "*/*"
        else:
            agent = (
                "Mozilla/5.0 (X11; Linux x86_64; rv:109.0) "
                "Gecko/20100101 Firefox/153.0"
            )
            accept = (
                "text/html,application/xhtml+xml,"
                "application/xml;q=0.9,*/*;q=0.8"
            )

        headers = {
            "User-Agent": agent,
            "Accept": accept,
        }
        if user_agent_type == "browser":
            headers["Accept-Language"] = "en-US,en;q=0.5"

        response = requests.get(
            url,
            headers=headers,
            stream=True,
            timeout=(5, 30),
        )
        response.raise_for_status()
    except requests.RequestException:
        return False

    return response

def get_remote_file_size(
    url: str = "",
    response: requests.Response | None = None,
) -> int:
    """Retrieve the content length of a remote file in bytes."""
    active_resp = url_is_alive(url) if response is None else response
    if not isinstance(active_resp, requests.Response):
        error_open_mess(url)
        raise SystemExit(1)

    content_length = active_resp.headers.get("Content-Length")
    return int(content_length) if content_length else 0

def get_remote_md5(url: str) -> str:
    """Calculate the MD5 hash of a remote file using chunked streaming."""
    response = url_is_alive(url)
    if not isinstance(response, requests.Response):
        error_open_mess(url)
        raise SystemExit(1)

    md5hash = md5()  # noqa: S324
    max_file_size = 100 * 1024 * 1024
    total_read = 0
    chunk_size = 4096

    try:
        for chunk in response.iter_content(chunk_size=chunk_size):
            if not chunk:
                break

            md5hash.update(chunk)
            total_read += len(chunk)

            if total_read > max_file_size:
                break
    except requests.RequestException:
        error_open_mess(url)
        raise SystemExit(1) from None

    return md5hash.hexdigest()

def get_md5_hash(file_path: str) -> str:
    """Calculate the MD5 hash of a local or remote file."""
    if file_path.startswith("/"):
        path_obj = Path(file_path)
        if not path_obj.is_file():
            return ""
        return md5(path_obj.read_bytes()).hexdigest()  # noqa: S324

    return get_remote_md5(file_path)

def check_md5sum(file1: str, file2: str) -> bool:
    """Compare MD5 checksums of two local or remote files."""
    return get_md5_hash(file1) == get_md5_hash(file2)
