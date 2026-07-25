# Git 分支清单与开发管理规范

版本: 1.0  
更新时间: 2026-07-25  
适用项目: AI Era Signals

本文档用于登记项目的所有 Git 分支及其主要定位，并提供防错分支管理规范，确保开发者与 AI 技术伙伴不会在错误的分支上编写代码。

---

## 1. 现有分支清单 (Branch Inventory)

| 分支名称 | 状态 | 基线说明与主要用途 | 切出基准 (Base) |
| :--- | :--- | :--- | :--- |
| **`main`** | 🟢 生产主线 | **生产稳定分支**。只允许通过审查测试的代码合并入此分支。不可直接在此分支开发大功能。 | N/A |
| **`mvp-personal-tool-baseline`** | 🔵 阶段基线 | **个人版 MVP 完成态基线分支**。包含首个完整的 Multi-Agent 流水线、AI-ROS 知识库、Arize Phoenix 调试与全套后端测试。 | `main` |
| **`feature/user-quota-foundation`** | 🟡 当前开发 | **用户体系与配额防护基础设施分支**。当前正在开发的项目，包含用户表、配额检查、BYOK 个人 Key 绑定与接口限流。 | `mvp-personal-tool-baseline` |
| **`feature/dual-entry-idea-review`** | ⚪ 历史功能 | **双入口灵感与评审功能分支**。包含早期双入口设计实验代码，已归档。 | `main` |

---

## 2. 分支管理与防错规范 (Branch Management Policy)

### 2.1 分支命名规范 (Naming Standard)
* `feature/<feature-name>`：新功能开发分支（例：`feature/user-quota-foundation`）。
* `bugfix/<issue-name>`：问题修复分支（例：`bugfix/fix-hydration-error`）。
* `release/<version>`：预发布与版本号分支（例：`release/v1.0.0`）。

### 2.2 启动新任务前的防错 Checkpoint（三问规则）
在开始编写任何新代码或切分支前，必须执行以下 3 步确认：
1. **确认当前所在分支**：运行 `git branch --show-current`，确保自己没有在 `main` 分支上直接写新功能。
2. **确认新分支的起点**：默认所有新 `feature/*` 分支必须从最新的阶段基线分支（如 `mvp-personal-tool-baseline`）或 `main` 切出。
3. **更新分支清单文档**：每新建一个长期功能分支，必须同步更新本文档的表格。

### 2.3 分支合并与提交防错 (Safety Rules)
* **严禁直接 Force Push 到 `main`**。
* 在合并分支到 `main` 之前，必须在本地运行全套自动化测试（`PYTHONPATH=.. .venv/bin/pytest`），确保测试 100% 通过。
