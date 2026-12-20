# Changelog

## [Unreleased]

## [0.1.0-alpha.1]

### Added

- 支持通过密码或加密私钥连接 Linux 主机并进行只读体检。首次连接时核对 SSH 主机指纹，再次连接时自动校验，指纹变化会阻止登录。
- 识别 openEuler、银河麒麟、统信 UOS、龙蜥、OpenCloudOS 等国产发行版。
- 概览汇总服务状态、监听范围和采集结果。服务列表显示真实名称，滚动时保留表头。
- 支持预览并下载 JSON 和 Markdown 报告，在线报告最多保留 15 分钟。
