"""同步单个套件的交付版本，发布时只读校验下拉选项和镜像标签。"""

import re
import sys
from pathlib import Path

import yaml

ENGINE_IMAGE = "veydeck/protocol-simulation-engine"
WORKFLOW = Path(".github/workflows/publish-suite-packages.yml")
NUMBER = r"(?:0|[1-9][0-9]*)"
PRE = rf"(?:{NUMBER}|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)"
VERSION = rf"{NUMBER}\.{NUMBER}\.{NUMBER}(?:-{PRE}(?:\.{PRE})*)?"


def replace_one(text: str, prefix: str, value: str) -> str:
    """只更新唯一匹配的标量，保留原文件缩进、注释及其余字段。"""
    result, count = re.subn(
        rf"^({prefix})[^\s#]+(?=[ \t]*(?:#.*)?$)",
        lambda match: match[1] + value,
        text,
        flags=re.MULTILINE,
    )
    if count != 1:
        raise ValueError(f"无法唯一定位版本字段：{prefix}")
    return result


def sync(slug: str, version: str, check: bool) -> None:
    """先核对套件身份及全部待写内容，避免发布选项指向其他套件。"""
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError("请选择一个有效套件")
    if len(version) > 128 or not re.fullmatch(VERSION, version):
        raise ValueError("版本必须是可用作镜像标签的 SemVer，不带 v 前缀或构建元数据")

    suite_id = f"veydeck.{slug}"
    directory = Path("suites") / suite_id
    manifest = directory / "suite.yaml"
    compose = directory / "compose.yaml"
    original = {p: p.read_text(encoding="utf-8") for p in (manifest, compose, WORKFLOW)}
    metadata = yaml.safe_load(original[manifest])["metadata"]
    if metadata["suiteId"] != suite_id or metadata["slug"] != slug:
        raise ValueError(f"{manifest} 中的套件标识与目录不一致")

    updated = {
        manifest: replace_one(original[manifest], r"  version: +", version),
        WORKFLOW: replace_one(original[WORKFLOW], rf" +- {slug}:", version),
    }
    # 网站管理的仓库名为单数，协议仿真的引擎镜像由环境变量指定。
    image = "website" if slug == "websites" else slug
    content = replace_one(original[compose], rf" +image: +veydeck/{image}:", version)
    if slug == "protocol-simulation":
        # 引擎由管理服务启动，运行时白名单必须与实际请求的镜像完全一致。
        updated[manifest] = replace_one(
            updated[manifest], rf" +- {ENGINE_IMAGE}:", version
        )
        content = replace_one(
            content,
            rf" +VEYDECK_SIM_ENGINE_IMAGE: +{ENGINE_IMAGE}:",
            version,
        )
    updated[compose] = content
    config = yaml.safe_load(updated[manifest])
    services = yaml.safe_load(content)["services"]
    managers = [
        service
        for service in services.values()
        if service.get("image") == f"veydeck/{image}:{version}"
    ]
    if len(managers) != 1:
        raise ValueError(f"{compose} 中的套件镜像缺失或重复")
    if slug == "protocol-simulation":
        engine = managers[0]["environment"]["VEYDECK_SIM_ENGINE_IMAGE"]
        allowed = config["runtime"].get("images")
        if (
            not isinstance(allowed, list)
            or engine != f"{ENGINE_IMAGE}:{version}"
            or engine not in allowed
        ):
            raise ValueError("runtime.images 白名单与 VEYDECK_SIM_ENGINE_IMAGE 不一致")
    if config["metadata"]["version"] != version:
        raise ValueError(f"未能更新 {manifest} 中的 metadata.version")
    workflow = yaml.load(updated[WORKFLOW], Loader=yaml.BaseLoader)
    options = workflow["on"]["workflow_dispatch"]["inputs"]["suite"]["options"]
    if f"{slug}:{version}" not in options:
        raise ValueError(f"{WORKFLOW} 缺少对应的套件选项")

    changes = [p for p in updated if updated[p] != original[p]]
    if check:
        if changes:
            raise ValueError(
                f"所选版本与交付文件不一致：{', '.join(map(str, changes))}"
            )
        return

    written = []
    try:
        for path in changes:
            written.append(path)
            path.write_text(updated[path], encoding="utf-8")
    except OSError:
        for path in written:
            if path.read_text(encoding="utf-8") != original[path]:
                path.write_text(original[path], encoding="utf-8")
        raise
    print(f"{suite_id} 已同步为 {version}，更新 {len(changes)} 个文件。")


def main() -> None:
    """发布校验直接接收 GitHub Actions 的单个选项，禁止批量发布。"""
    if len(sys.argv) != 3:
        sys.exit("用法：./set-version.sh <套件> <版本> | --check <套件>:<版本>")
    arg, value = sys.argv[1:]
    if arg == "--check":
        slug, _, version = value.partition(":")
        sync(slug, version, check=True)
    else:
        sync(arg, value, check=False)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as error:
        sys.exit(f"套件版本处理失败：{error}")
