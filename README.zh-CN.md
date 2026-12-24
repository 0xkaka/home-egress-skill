# home-egress-skill

**拿齐证据再放行的家宽出口核验工具包：出口稳定性与延迟实测、跨时段 IP 漂移台账分析、OpenVPN 白名单安全审计，以及 URnetwork / VPN Gate 代理管理。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B%20%E9%9B%B6%E7%AC%AC%E4%B8%89%E6%96%B9%E4%BE%9D%E8%B5%96-brightgreen.svg)](pyproject.toml)
[![Tests](https://github.com/0xkaka/home-egress-skill/actions/workflows/tests.yml/badge.svg)](https://github.com/0xkaka/home-egress-skill/actions/workflows/tests.yml)

[English](README.md) · **简体中文** · [快速开始](#快速开始) · [命令一览](#命令一览) · [v22-增强内容](#v22-增强内容) · [安全边界](#安全边界)

---

## 简介

`home-egress-skill` 是一个标准的 AI Agent Skill（`SKILL.md`）+ 零第三方依赖 Python 3.9+ CLI（[`skills/home-egress/scripts/egress.py`](skills/home-egress/scripts/egress.py)）：

- **证据驱动的出口核验（`check-ip`）**：三次完整 `curl` 实测探测（禁用环境代理回退、凭据不进命令行参数），经 HTTPS 查询 `api.ipquery.io` 归属与风险标记并执行本地 PTR 反查；输出 `latency_summary` 延迟统计与逐项核验明细 `assessment.checks`，严格模式 `--strict` 未通过返回退出码 `3`。
- **台账统计与漂移检测（`ledger`）**：直接读取 `check-ip --ledger` 写入的 `0600` 私密 JSONL 台账，汇总过检率、去重出口 IP、国家覆盖与同标签连续运行之间的 IP 漂移事件，支持 `--fail-on-drift` 自动化门禁。
- **白名单 OpenVPN 安全审计（`ovpn-audit`）**：扫描未知 `.ovpn` 文件或 VPN Gate Base64 配置中的高危命令执行/外部引用指令，遇到不支持语法直接阻止写出，导出过滤副本前二次复检并落盘为 `0600` 文件。
- **URnetwork 托管代理全流程（`urnetwork`）**：免登录查全球实时节点供给、离线 `--dry-run` 预演、标准输入登录、内存中直接核验托管代理（`--urnetwork-client-id`），并支持私密导出为 **Clash/Mihomo**、**sing-box**、**Shadowrocket**、`curl -q -K` 与标准 **代理 URI**。
- **VPN Gate 部署方案决策（`vpngate decide`）**：按已确认的手头资源为 [`vpngate-auto-sub`](https://github.com/erick-hj010/vpngate-auto-sub) 匹配 4 种部署形态。

## 快速开始

### 方式一：安装为 AI Agent 技能

支持 Antigravity、Claude Code、Codex、Cursor、Hermes、Grok、OpenClaw 等兼容 `SKILL.md` 的 Agent：

```bash
npx skills add 0xkaka/home-egress-skill
```

或使用免 Node.js、带冲突备份保护的 Shell 安装器：

```bash
git clone https://github.com/0xkaka/home-egress-skill.git
cd home-egress-skill
./install.sh --target antigravity --dry-run --backup
./install.sh --target antigravity --backup
```

`--target` 支持：`agents,claude,codex,hermes,grok,antigravity,cursor,openclaw`，另支持 `--copy` 与 `--uninstall`。

### 方式二：安装全局 CLI（`pipx` / `uv`）或直接运行脚本

```bash
# 安装 `home-egress` 命令（零第三方运行依赖）
pipx install git+https://github.com/0xkaka/home-egress-skill.git
# 或：uv tool install git+https://github.com/0xkaka/home-egress-skill.git

# 也可以不安装直接跑（仅需 Python 3.9+ 标准库；实测探针需 curl）
CLI=skills/home-egress/scripts/egress.py
python3 "$CLI" doctor
python3 "$CLI" urnetwork create --country JP --dry-run --json
python3 "$CLI" vpngate decide --has-vps --json
```

## 命令一览

| 命令 | 用途 |
| --- | --- |
| `doctor` | 检查 Python、`curl`、`git`、`npx`、`mihomo >= 1.19.34`、`sing-box`、`openvpn`、URnetwork 凭据状态及已装技能。 |
| `check-ip` | 3 次稳定性与延迟探测 + HTTPS IPQuery 归属与本地 PTR 反查 + 国家/IP 严格校验 + `0600` 台账记录。 |
| `ledger` | 分析 `0600` JSONL 审计台账（过检率、历史 IP、按标签统计、IP 漂移事件、`--fail-on-drift`）。 |
| `ovpn-audit` | `.ovpn` 白名单安全审计（支持 `- --base64`），可用 `--sanitize-out` 写入复检后的 `0600` 副本。 |
| `urnetwork ...` | `login`、`locations`、`providers`、`create`、`hunt`（自动连抽并核验最多 5 个钉死节点）、`list`、`remove`、`rotate`、`export`（支持 `clash` / `sing-box` / `shadowrocket` / `v2rayn` / `curl` / `uri`，可选双路 DoH `--resolve-ip --with-loop-guard`）。 |
| `vpngate decide` | 根据已确认资源（`--overseas` / `--has-vps` / `--has-airport` / `--has-cloudflare`）推荐 `vpngate-auto-sub` 部署形态。 |

<details>
<summary>常用 CLI 示例</summary>

```bash
CLI="python3 skills/home-egress/scripts/egress.py"

# 1. 严格模式核验本地代理端口是否为日本家宽候选
$CLI check-ip --proxy http://127.0.0.1:7890 --expect-country JP --strict --json

# 2. 写入私有 0600 台账，后续一键分析历史过检率与 IP 是否漂移
$CLI check-ip --proxy http://127.0.0.1:7890 --label jp-main --ledger "$HOME/egress-audit.jsonl" --strict --json
$CLI ledger "$HOME/egress-audit.jsonl" --label jp-main --fail-on-drift --json

# 3. 免登录查 URnetwork 供给，随后经 stdin 安全登录并查看现有槽位
$CLI urnetwork locations --query "Singapore" --type country --json
printf '%s' "<AUTH_CODE>" | $CLI urnetwork login --code-stdin --save --json
$CLI urnetwork list --json

# 4. 一键自动抽卡淘美国纯净家宽（最多 5 次，失败自动清理临时槽位）并导出带防环路规则的 sing-box 配置
$CLI urnetwork hunt --country US --max-tries 5 --export-format sing-box --resolve-ip --with-loop-guard --out "$HOME/ur-singbox.json" --json

# 5. 内存直验托管代理（含 generate_204 / x.com / 测速），并私密导出为 V2rayN 明文 / Clash / URI
$CLI check-ip --urnetwork-client-id "$PROXY_ID" --expect-country US --verify-connectivity --strict --json
$CLI urnetwork export --client-id "$PROXY_ID" --format v2rayn --protocol https --out "$HOME/ur-v2rayn.txt"
$CLI urnetwork export --client-id "$PROXY_ID" --format clash --protocol https --out "$HOME/ur-clash.yaml"
$CLI urnetwork export --client-id "$PROXY_ID" --format uri --protocol https --out "$HOME/ur-proxy.uri"

# 6. 审计下载的 .ovpn 配置并输出 0600 过滤副本待复核
$CLI ovpn-audit candidate.ovpn --sanitize-out "$HOME/filtered.ovpn" --json
```

</details>

## v2.2 增强内容

1. **新增「一键自动淘家宽」子命令（`urnetwork hunt`）**：按速度排序目标国家/地区 provider，逐个钉死建临时代理（单轮硬限制最多 5 次，贴合免费档限额），等待 3 秒生效后依次执行 3 次稳定性探测 + HTTPS IPQuery 双 false 校验 + `generate_204` / `x.com` / 小文件测速；不合格时**仅清理本轮新建的临时槽位**（绝不误删账号原有代理），遇到配额或套餐报错立刻停机，抽中即自动私密导出 `0600` 文件。
2. **新增真实连通性与吞吐测速（`check-ip --verify-connectivity`）**：通过隔离 `curl` 实测 `google.com/generate_204`、`x.com` 状态码及 256 KiB 下载速度（不打印正文、不泄露凭据），并将 `connectivity_ok` 纳入 `assessment.checks` 与 `--strict` 门禁。
3. **双路 DoH 真 IP 解析与 `sing-box` TUN 防环路导出（`--resolve-ip --with-loop-guard`）**：同时查询 Google DoH 与 Cloudflare DoH 获取网关真实公网 IPv4（拒绝本地 `198.18.0.0/15` Fake-IP），HTTPS 代理自动保留原始 `tls.server_name`，并生成 `tun_route_exclude_address` 与直连路由规则防止 TUN 流量环路。
4. **新增 V2rayN 明文导入格式（`--format v2rayn`）**：输出明文标准导入链接（不做 Base64 编码，避免 V2rayN 导入乱码），默认脱敏，配合 `--out` 写入 `0600` 私密文件。

## v2.1 增强内容

本仓库基于上游 `residential-egress-skill` v2.0.0 扩展演进，主要改进如下：

1. **新增 `sing-box` 与 `uri` 导出格式**：`urnetwork export` 除 `clash`、`shadowrocket`、`curl` 外，现原生支持导出 sing-box JSON outbound（HTTPS 自动配置 TLS SNI 与证书校验）及标准百分号编码代理 URI（可直接用于 `ALL_PROXY`、Playwright、Python HTTP 客户端等）。
2. **新增 `ledger` 台账分析与漂移检测命令**：针对 `check-ip --ledger` 记录的私有 JSONL 台账，一键汇总过检率、历史唯一 IP、国家分布、分标签统计及跨时段 IP 漂移记录；加 `--fail-on-drift` 时检测到漂移即返回退出码 `3`，方便接入定时任务或监控告警。
3. **探测延迟统计与逐项门禁明细**：`check-ip` 新增 `latency_summary`（`min_ms` / `avg_ms` / `max_ms`）和结构化布尔清单 `assessment.checks`，AI Agent 和脚本无需解析自然语言即可精准定位未通过的核验项。
4. **扩充多地区家宽 PTR 与机房特征库**：补充中国香港、新加坡、中国台湾、韩国、澳新、欧洲与北美常见消费级宽带 PTR 后缀，并增加 Scaleway、Kamatera、M247、Datacamp、UpCloud、Leaseweb、Psychz 等云/VPS 特征识别。
5. **标准 Python 打包与 `sing-box` 环境体检**：新增零依赖 `pyproject.toml`（支持 `pipx` / `uv tool install` 安装为 `home-egress` 命令），`doctor` 同步检测 `sing-box` 版本。

## 运行测试

```bash
REQUIRE_LOOPBACK_TESTS=1 python3 -m unittest discover -s tests -v
```

全部用例基于 Python 标准库 `unittest` 离线运行（含两项本地回环模拟服务集成测试），并已配置 GitHub Actions 在 Python 3.9 / 3.12 / 3.14 自动执行。

## 安全边界

- `check-ip` 仅核验本地可测证据，`RESIDENTIAL_CANDIDATE` 属于启发式候选结论，不替第三方背书真实归属、欺诈分或未来稳定性。
- URnetwork 托管代理与可选 MCP `fetch`（[`.mcp.json`](.mcp.json)）均在服务端终结连接，志愿节点亦由第三方运营；目标网站务必使用 `https://`，切勿经公共家宽池处理网银、支付或主密码。
- 凭据、私密导出和审计台账均强制 `0600` 普通单链文件且拒绝跟随软链。详见 [SECURITY.md](SECURITY.md)。

## 配套在线工具

- **[VPS叮 IP 实验室（vpsding.com/ip/）](https://vpsding.com/ip/)**：免费 32 源融合 IP 纯净度与 Claude 20 域名分流在线检测（整合 AbuseIPDB + 9 大实时 DNSBL + Scamalytics / ProxyCheck.io / IP-API / IPQuery.io / Shodan + 同 `/24` 邻居污染 + BGP 拓扑 / RDAP / WebRTC 泄露）。
- **[HomePort（0xkaka/homeport）](https://github.com/0xkaka/homeport)**：一键把机场改造成住宅 IP 链式出口的配置生成器，支持 Clash / Mihomo / 小火箭 / Surge / Loon / sing-box（[在线一键页](https://0xkaka.github.io/homeport/)）。

## 致谢与许可证

- 基于 [MIT 许可证](LICENSE) 开源。
- 衍生并扩展自上游项目 [`Aviatorxx/residential-egress-skill`](https://github.com/Aviatorxx/residential-egress-skill)（MIT, Copyright (c) 2026 Aviatorxx）。
- 上游生态：[URnetwork](https://ur.io) · [`vpngate-auto-sub`](https://github.com/erick-hj010/vpngate-auto-sub) · [VPN Gate](https://www.vpngate.net/)
