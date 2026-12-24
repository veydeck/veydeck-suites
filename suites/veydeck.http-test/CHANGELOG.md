# Changelog

格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [Semantic Versioning](https://semver.org/lang/zh-CN/)。

## [Unreleased]

## [0.1.0-alpha.2] - 2026-12-24

### Changed

- 工作区操作失败时使用短暂通知，HTTP 响应和测试诊断仍保留在结果区。首次读取失败可直接重试，记录刷新失败时保留已有详情。
- 窄窗口下分行显示请求地址，避免路径输入框被挤压。
- 界面统一使用浅色和深色纯色主题。独立打开时跟随系统，在主控中打开时跟随主控切换。

## [0.1.0-alpha.1] - 2026-12-20

- 新增 HTTP 请求工作台，支持保存请求、查看响应并从同一配置发起压测。
- 新增线性场景和运行历史，支持在同一轮迭代的步骤之间传递 JSON 字段。
