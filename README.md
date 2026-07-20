# Dev Hub — 轻量级个人项目监控面板

Dev Hub 是一个本地优先、只读的个人开发项目总览页。它把分散在电脑上的智能体、工具和其他项目汇总到一个中文网页中，展示项目入口、Git 状态和明确配置的健康检查结果。

它适合个人开发者管理多个本地项目，但不负责执行任意命令，也不取代各项目自己的管理后台、进程管理器或完整可观测性平台。

## 主要能力

- 从指定目录发现一级项目候选项，不自动纳管。
- 使用兼容 GitWildMatch 的 `.devhubignore` 排除目录。
- 使用 `config.yaml` 中的保护目录阻止扫描和注册敏感路径。
- 通过 `.dev-hub.yml` 或命令行显式注册项目。
- 展示项目入口、Git 分支、未提交文件数量及健康状态。
- 只根据显式配置的 TCP/HTTP 检查判断在线状态；未配置时显示“未监控”。
- 注册表写入使用单写者锁，并追加不含原始路径的审计事件。
- 网页仅允许绑定回环地址，且拒绝所有 POST 请求。

## 快速开始

需要 Python 3.13 和 [uv](https://docs.astral.sh/uv/)。在 PowerShell 中执行：

```powershell
git clone https://github.com/caozuohua/dev-hub.git
Set-Location .\dev-hub

Copy-Item config.example.yaml config.yaml
Copy-Item .devhubignore.example .devhubignore
Copy-Item registry\projects.example.yaml registry\projects.yaml

uv sync --extra dev
uv run dev-hub validate
uv run dev-hub discover --json
```

打开 `config.yaml`，把 `scan_roots` 改成项目父目录，把不允许扫描的目录加入 `safety.protected_roots`。本机配置和项目注册表默认不会提交到 Git。

启动本地网页：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start_dev_hub.ps1
```

然后访问 <http://127.0.0.1:8790/>。在启动终端按 `Ctrl+C` 即可停止。

## 纳管项目

推荐在待纳管项目根目录添加 `.dev-hub.yml`：

```yaml
version: 1
id: example-agent
category: agent
visibility: private
level: L1
links:
  dashboard: http://127.0.0.1:8900/
  documentation: docs/README.md
health:
  type: tcp
  host: 127.0.0.1
  port: 8900
runtime:
  type: manual
```

卡片标题默认使用文件夹名。只有需要覆盖显示名称时才添加 `name`；`description` 也是可选字段，未配置时保持空白：

```yaml
name: 智能体实验室
description: 本机智能体实验项目。
```

显式注册项目：

```powershell
uv run dev-hub add D:\Projects\example-agent --json
```

没有清单文件时，也可以创建仅包含路径、文件夹名和命令行指定分类的 L0 条目：

```powershell
uv run dev-hub add D:\Projects\example-tool --category tool --json
```

发现功能只生成候选项，永远不会自动注册或执行项目。

## 排除与安全模型

`.devhubignore` 使用 GitWildMatch 语法，例如：

```gitignore
*-backups/
*.worktrees/
large-generated-project/
!safe-example-backups/
```

否定规则可以重新包含普通排除项，但无法覆盖 `safety.protected_roots`。扫描器只查看一级目录名称和少量项目标记路径，不索引项目文件内容。

项目清单和行为配置中禁止保存凭据、令牌、Cookie 或授权头。未来集成如需凭据，只能放在 `.env` 中，且网页不得返回这些内容。

## 常用命令

```powershell
uv run dev-hub list --json
uv run dev-hub discover --json
uv run dev-hub validate --json
uv run dev-hub add PATH --category agent --json
uv run dev-hub serve --open
```

## 项目成熟度

- `L0`：项目目录和 Git 元数据。
- `L1`：增加 HTTP 或 TCP 健康检查。
- `L2`：预留给经过审计、列入白名单的生命周期适配器。
- `L3`：项目自带详细运维控制台。

当前网页刻意保持只读，尚不提供项目启动、停止或任意命令执行能力。

## 开发检查

```powershell
uv run ruff check .
uv run mypy src
uv run pytest -q
```

## 许可证

[MIT](LICENSE)
