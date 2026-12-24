"""用离线发布资产验证跨页聚合、通道筛选和图标选择。"""

import hashlib
import json
import runpy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from unittest.mock import patch

build = runpy.run_path(str(Path(__file__).with_name("build-index.py")))["build"]


class IndexTests(unittest.TestCase):
    """只替换解包函数，保留真实的文件校验、索引生成和序列化。"""

    def test_published_versions(self) -> None:
        """较晚发布的低版本、旧预发布和不同套件不能挤掉各自的最新版本。"""
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            pages: list[list[dict[str, Any]]] = [[], []]
            packages = {}
            for i, (suite, version) in enumerate(
                [
                    ("one", "1.9.0"),
                    ("two", "2.0.0-rc.1"),
                    ("one", "1.10.0"),
                    ("two", "2.0.0"),
                    ("one", "2.0.0-beta.10"),
                    ("one", "2.0.0-beta.2"),
                    ("three", "1.0.0-alpha.10"),
                    ("three", "1.0.0-alpha.2"),
                    ("one", "2.0.0-alpha.12"),
                    ("two", "1.0.0+new"),
                ]
            ):
                tag = f"{suite}-{version}"
                path = root / f"{tag}.vsp"
                data = tag.encode()
                path.write_bytes(data)
                packages[path] = (
                    {"metadata": {"suiteId": suite, "version": version}},
                    data,
                )
                pages[i % 2].append(
                    {
                        "draft": False,
                        "tag_name": tag,
                        "published_at": str(10 - i).zfill(2),
                        "assets": [
                            {
                                "name": path.name,
                                "size": len(data),
                                "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
                            }
                        ],
                    }
                )
            with patch.dict(build.__globals__, read_package=packages.__getitem__):
                build(pages, root, root)
            groups = json.loads((root / "index.json").read_bytes())["suites"]
            self.assertEqual(
                {g["suiteId"]: [v["tag"] for v in g["versions"]] for g in groups},
                {
                    "one": ["one-2.0.0-beta.10", "one-1.10.0"],
                    "two": ["two-2.0.0"],
                    "three": ["three-1.0.0-alpha.10"],
                },
            )
            self.assertEqual(
                (root / "icons/one.png").read_bytes(), b"one-2.0.0-beta.10"
            )
