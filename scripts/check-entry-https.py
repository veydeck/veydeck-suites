"""在生成交付包之前检查 Web 入口和平台保留文件。"""

import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("缺少 PyYAML，请先安装 python3-yaml 或 PyYAML。")


def validate(root: Path) -> None:
    """只约束平台代理的 Web 服务，不改变其他业务协议。"""
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if relative.parts[0] in {
            ".entry-tls", "entry-token", "suite-agent.json", "runtime",
            "compose.entry-tls.yaml", "compose.runtime.yaml", "compose.resources.yaml",
        } or path.suffix.lower() in {".key", ".pem", ".p12", ".pfx"}:
            raise ValueError(f"不能打包平台运行文件或证书材料 {relative}")

    manifest = yaml.safe_load((root / "suite.yaml").read_text(encoding="utf-8"))
    version = manifest["compatibility"]["platformContractVersion"]
    if type(version) is not int or version != 1:
        raise ValueError("platformContractVersion 必须为整数 1")
    compose = yaml.safe_load((root / "compose.yaml").read_text(encoding="utf-8"))
    ids = set()
    for entry in manifest["appEntries"]:
        if entry["id"] in ids:
            raise ValueError("入口 ID 重复")
        ids.add(entry["id"])
        if entry["type"] == "compose_detail":
            continue
        if entry["type"] != "proxied_web" or entry.get("protocol", "https") != "https":
            raise ValueError("Web 入口仅支持 HTTPS")
        service, port = entry["service"], entry["port"]
        if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", service):
            raise ValueError("Web 服务名称无效")
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("Web 入口端口无效")
        path = entry.get("path", "/")
        if path.startswith("//") or "://" in path or "\\" in path:
            raise ValueError("Web 入口仅允许站内路径")
        declarations = [s for s in manifest.get("services", []) if s["name"] == service]
        if len(declarations) != 1:
            raise ValueError(f"{service} 需要唯一的 services 健康检查声明")
        health = declarations[0]["health"]
        if (health["type"], health["path"], health["port"]) != ("https", "/health", port):
            raise ValueError(f"{service} 必须在入口端口 {port} 提供 HTTPS /health")
        web = compose["services"][service]
        check = web.get("healthcheck", {})
        test = check.get("test")
        command = " ".join(test) if isinstance(test, list) else test
        if (check.get("disable") or not command or command == "NONE"
                or "http://" in command.lower() or "--insecure" in command
                or re.search(r"(?:^|\s)-[a-zA-Z]*k[a-zA-Z]*(?:\s|$)", command)):
            raise ValueError(f"{service} 需配置启用证书校验的健康检查")
        if "user" in web and not re.fullmatch(r"(?:root|[0-9]+)(?::[^:]+)?", str(web["user"])):
            raise ValueError(f"{service} 请使用数字 UID 以便分配私钥读取权限")


if __name__ == "__main__":
    try:
        validate(Path(sys.argv[1]))
    except (KeyError, TypeError, ValueError, AttributeError, OSError, yaml.YAMLError) as error:
        sys.exit(f"套件入口检查失败：{error}")
