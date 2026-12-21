"""从正式发布的不可变资产生成官方目录，不执行交付包内的任何代码。"""

import base64
import hashlib
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import yaml

LIMIT = 50 * 1024 * 1024
REPO = "veydeck/veydeck-suites"
VERSION = r"(?:0|[1-9]\d*)"
PRE = rf"(?:{VERSION}|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)"
SEMVER = (
    rf"{VERSION}\.{VERSION}\.{VERSION}(?:-{PRE}(?:\.{PRE})*)?(?:\+[\w-]+(?:\.[\w-]+)*)?"
)


def read_package(path: Path) -> tuple[dict[str, Any], bytes] | None:
    """在内存限额内读取所需文件。排除采用旧 HTTP 入口的历史版本。"""
    files: dict[str, bytes] = {}
    total = 0
    with tarfile.open(path, mode="r|gz") as archive:
        for item in archive:
            name = Path(item.name)
            if name.is_absolute() or ".." in name.parts:
                raise ValueError("包内路径无效")
            if item.isdir():
                continue
            total += item.size
            if not item.isfile() or total > LIMIT or str(name) in files:
                raise ValueError("包内存在链接、重复文件或体积超限")
            stream = archive.extractfile(item)
            if stream is None:
                raise ValueError("套件文件读取失败")
            files[str(name)] = stream.read()
    manifest = yaml.safe_load(files["suite.yaml"])
    for entry in manifest["appEntries"]:
        if entry["type"] == "proxied_web" and not any(
            service["name"] == entry["service"]
            and service.get("health", {}).get("type") == "https"
            for service in manifest.get("services", [])
        ):
            return None
    with TemporaryDirectory() as temp:
        for name in ("suite.yaml", "compose.yaml"):
            (Path(temp) / name).write_bytes(files[name])
        subprocess.run(
            ["python3", str(Path(__file__).with_name("check-entry-https.py")), temp],
            check=True,
        )
    meta = manifest["metadata"]
    if not re.fullmatch(SEMVER, meta["version"], re.ASCII) or not re.fullmatch(
        SEMVER, meta["minVeydeckVersion"], re.ASCII
    ):
        raise ValueError("无效版本号")
    icon = files[meta["icon"]]
    if not icon.startswith(b"\x89PNG\r\n\x1a\n") or len(icon) > 1024 * 1024:
        raise ValueError("图标无效或过大")
    return manifest, icon


def build(pages: list[list[dict[str, Any]]], output: Path, cache: Path) -> None:
    """跨页聚合同一套件的版本，按发布时间选用最新图标，安装排序由主控负责。"""
    suites: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    output.mkdir(parents=True, exist_ok=True)
    (output / "icons").mkdir(exist_ok=True)
    releases = [release for page in pages for release in page if not release["draft"]]
    for release in sorted(releases, key=lambda r: r["published_at"], reverse=True):
        tag = release["tag_name"]
        assets = [a for a in release["assets"] if a["name"].endswith(".vsp")]
        if not assets:
            continue
        if len(assets) != 1 or not re.fullmatch(r"[a-zA-Z0-9_.+-]+", tag):
            raise ValueError("发布标签或资产数量异常")
        asset = assets[0]
        if (
            asset["name"] != tag + ".vsp"
            or not 0 < asset["size"] <= LIMIT
            or tag in seen
        ):
            raise ValueError("发布资产名、大小或版本唯一性异常")
        seen.add(tag)
        path = cache / asset["name"]
        if not path.exists():
            url = f"https://github.com/{REPO}/releases/download/{tag}/{path.name}"
            subprocess.run(
                [
                    "curl",
                    "-fsSL",
                    "--proto",
                    "=https",
                    "--retry",
                    "3",
                    "--max-time",
                    "120",
                    "--max-filesize",
                    str(LIMIT),
                    "-o",
                    str(path),
                    url,
                ],
                check=True,
            )
        checksum = hashlib.sha256(path.read_bytes()).hexdigest()
        if (
            path.stat().st_size != asset["size"]
            or asset["digest"] != "sha256:" + checksum
        ):
            raise ValueError(f"发布资产校验失败 {tag}")
        parsed = read_package(path)
        if parsed is None:
            print(f"跳过旧版 HTTP 入口 {tag}")
            continue
        manifest, icon = parsed
        meta = manifest["metadata"]
        suite_id = meta["suiteId"]
        if (
            not re.fullmatch(r"[a-zA-Z0-9_.-]+", suite_id)
            or tag != f"{suite_id}-{meta['version']}"
        ):
            raise ValueError("套件身份与发布标签不一致")
        if suite_id not in suites:
            (output / "icons" / f"{suite_id}.png").write_bytes(icon)
            suites[suite_id] = {
                "suiteId": suite_id,
                "icon": "data:image/png;base64," + base64.b64encode(icon).decode(),
                "versions": [],
            }
        suites[suite_id]["versions"].append(
            {
                "manifest": manifest,
                "tag": tag,
                "asset": path.name,
                "sizeBytes": asset["size"],
                "sha256": checksum,
                "publishedAt": release["published_at"],
            }
        )
    body = json.dumps(
        {"schemaVersion": 1, "suites": [suites[key] for key in sorted(suites)]},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    if not suites or len(body) > 16 * 1024 * 1024:
        raise ValueError("空目录或超过主控索引体积限制")
    (output / "index.json").write_bytes(body)
    print(f"已生成 {len(suites)} 个套件的目录")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        build(
            json.loads(Path(sys.argv[1]).read_bytes()),
            Path(sys.argv[2]),
            Path(sys.argv[3]) if len(sys.argv) > 3 else Path(directory),
        )
