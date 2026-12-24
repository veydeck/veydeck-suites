# 协议仿真（veydeck.protocol-simulation）

协议仿真套件通过受控工作负载提供 19 种协议的基础蜜罐服务、协议认证、交互审计与整实例 PCAP 取证。每种协议提供一条 `<协议> 蜜罐服务` 基础规则。

## 版本与镜像

| 项目 | 版本或引用 |
| --- | --- |
| 套件版本 | 以 `suite.yaml` 的 `metadata.version` 为准 |
| API/UI 镜像 | `veydeck/protocol-simulation:<版本>` |
| engine 镜像 | `veydeck/protocol-simulation-engine:<版本>` |

`compose.yaml` 引用 API/UI 镜像，并通过 `VEYDECK_SIM_ENGINE_IMAGE` 指定 engine 镜像。引擎镜像必须与 `suite.yaml` 的 `runtime.images` 白名单条目完全一致。版本日志见 [CHANGELOG.md](CHANGELOG.md)。

## 协议能力

| 协议 | 服务与认证 |
| --- | --- |
| HTTP | 页面、自定义路径响应、Basic 与表单登录、会话保持及退出 |
| SMTP、POP3、IMAP | 欢迎语、能力发现、具名认证与合成邮件交互 |
| SSH、FTP、Telnet | 具名认证与有限合成交互；SSH 提供加密登录和虚拟命令 |
| MySQL、PostgreSQL、MongoDB | 服务发现、凭据认证与合成查询 |
| SMB | SMB 2.0.2/2.1、NTLMv2、会话签名与固定合成只读共享 |
| LDAP | 匿名 RootDSE、具名 Simple Bind 与基准 DN 合成查询 |
| Redis、MQTT | 匿名访问策略、配置凭据校验与有限命令交互 |
| DNS、Memcached、SNMP | DNS TCP/UDP 查询、Memcached 版本/统计、SNMP v1/v2c 查询 |
| VNC | 挑战响应认证与静态虚拟画面 |
| RDP | X.224 标准安全协商；不提供完整登录或桌面会话 |

HTTP、邮件、FTP、LDAP、MQTT、Redis、MongoDB 支持可选 TLS 端点；邮件、FTP、LDAP 还支持主端口 TLS 升级。MySQL 与 PostgreSQL 在主端口协商 TLS。

DNS 的 TCP/UDP 端点共用一个主机端口，默认映射至 `1053`；SNMP 使用 UDP。其他协议按能力声明发布必需或可选端点。

认证事件通过可点击概要进入结构化详情，默认显示实际捕获的认证材料；原始 JSON 可按需展开。审计与抓包归属当前实例，实例下线后清理关联审计。

## 规则与更新

规则由 `veydeck-sim-rules` 维护，通过签名 `.vprp` 导入套件，与 `.vsp` 独立交付。规则格式和行为须符合 API/UI 与 engine 的能力契约。

更新顺序：

1. 在部署节点准备清单指定的两个镜像。
2. 更新并启动套件 API/UI。
3. 导入匹配当前能力的规则包。
4. 下线并重新部署需要更新的协议实例。

运行中的协议实例保持部署时的镜像和规则配置，套件更新不自动替换实例。

## 交付与打包

本目录包含 `suite.yaml`、`compose.yaml`、`.env.example`、`assets/suite-icon.png`、`README.md` 和 `CHANGELOG.md`。

```bash
./scripts/package.sh suites/veydeck.protocol-simulation
```

产物为 `dist/veydeck.protocol-simulation-0.1.0-alpha.3.vsp`。API 服务由主控代理访问；Agent 提供实例隔离的运行时挂载及 `workloads.manage`、`captures.manage`、`operation-logs.write` 能力。

## 源码与规范

- [协议仿真源码](https://github.com/veydeck/veydeck-suite-protocol-simulation)
- [协议服务识别与认证验收规范](https://github.com/veydeck/veydeck-suite-protocol-simulation/blob/main/docs/protocol-discovery.md)
- [套件设计规范](https://github.com/veydeck/veydeck-docs/blob/main/simulation/Veydeck协议仿真模块设计规范.md)
- [规则包设计规范](https://github.com/veydeck/veydeck-docs/blob/main/simulation/Veydeck协议仿真规则包设计规范.md)
