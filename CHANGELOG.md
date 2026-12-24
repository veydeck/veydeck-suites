# Changelog

## [Unreleased]

### Changed

- 官方目录按套件只提供最新正式版和比它更新的最新预发布版，历史安装包仍可从 GitHub Releases 下载。

### Added

- 套件中心可通过官方签名目录发现和下载符合 HTTPS 入口要求的已发布版本。

## [0.1.0-alpha.1] - 2026-10-13

### Added

- 创建 Veydeck Compose 套件交付仓库。
- 提供主机扫描、流量解析和协议仿真三个套件的 `suite.yaml`、Compose 配置、图标及版本日志。
- 提供 `.vsp` 套件包校验、批量打包和手动 GitHub Release 发布流程。
- 所有套件声明 Veydeck 平台运行契约版本 `1`，并固定引用 `veydeck` Docker Hub 镜像。
