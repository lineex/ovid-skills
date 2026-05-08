# Ovid Skills for Claude Code

[English](#english) | [中文](#中文)

Claude Code skills that let Claude operate Ovid through Chrome DevTools MCP: login/session reuse, database selection, command-line searching, result parsing, record detail extraction, citation export, full-text/PDF access, and Zotero push.

This project mirrors the operating pattern of `cookjohn/sd-skills`: keep the browser session as the source of truth, use Chrome DevTools MCP instead of scraping from outside the browser, avoid storing credentials, and return compact structured JSON from page scripts.

---

<a id="english"></a>

## English

### Prerequisites

- Claude Code CLI
- Chrome browser
- Chrome DevTools MCP server
- Institutional Ovid access, OpenAthens/Shibboleth/EZProxy/WebVPN access, or a personal/institutional Ovid session
- Zotero desktop, optional, for citation import
- Python 3, optional, for the Zotero helper script

### Skills

| Skill | Description | Invocation |
|-------|-------------|------------|
| `ovid-login` | Open Ovid, detect login/session state, and wait for manual institutional authentication when needed | `/ovid-login` |
| `ovid-database-select` | Select MEDLINE, Embase, PsycINFO, Journals@Ovid, or other Ovid resources | `/ovid-database-select MEDLINE Embase` |
| `ovid-search` | Run a basic keyword search on the selected Ovid database(s) | `/ovid-search sepsis acute kidney injury` |
| `ovid-advanced-search` | Build and run Ovid command-line searches with fields, years, authors, journal, DOI/PMID, and limits | `/ovid-advanced-search title: sepsis author: Singer year: 2020-2025` |
| `ovid-parse-results` | Re-parse the current Ovid results page into structured records | internal |
| `ovid-navigate-pages` | Move through result pages, change page size, sort, or switch display format | `/ovid-navigate-pages next` |
| `ovid-record-detail` | Extract full metadata from an Ovid record page | `/ovid-record-detail 3` |
| `ovid-export` | Export selected/current Ovid records as RIS/BibTeX/text or push metadata to Zotero | `/ovid-export selected format: ris` |
| `ovid-download` | Open/download accessible Ovid PDF or HTML full text using the active browser session | `/ovid-download 3` |

### Agent

`ovid-researcher` coordinates all skills. It follows the workflow:

1. Login/session check
2. Database selection
3. Search or advanced search
4. Parse results
5. Record details
6. Export or download

### Install Chrome DevTools MCP

```bash
claude mcp add chrome-devtools -- npx -y chrome-devtools-mcp@latest
```

Recommended anti-detection configuration:

```json
{
  "mcpServers": {
    "chrome-devtools": {
      "command": "npx",
      "args": [
        "-y",
        "chrome-devtools-mcp@latest",
        "--ignoreDefaultChromeArg=--enable-automation",
        "--ignoreDefaultChromeArg=--disable-infobars",
        "--chromeArg=--disable-blink-features=AutomationControlled"
      ]
    }
  }
}
```

### Install These Skills

From this repository:

```bash
mkdir -p .claude
cp -r skills agents .claude/
```

Or copy into an existing Claude Code project:

```bash
cp -r D:/AIcodex/ovid-skills/skills your-project/.claude/skills
cp -r D:/AIcodex/ovid-skills/agents your-project/.claude/agents
```

### Project Structure

```text
agents/
└── ovid-researcher.md
skills/
├── ovid-login/SKILL.md
├── ovid-database-select/SKILL.md
├── ovid-search/SKILL.md
├── ovid-advanced-search/SKILL.md
├── ovid-parse-results/SKILL.md
├── ovid-navigate-pages/SKILL.md
├── ovid-record-detail/SKILL.md
├── ovid-export/
│   ├── SKILL.md
│   └── scripts/push_to_zotero.py
└── ovid-download/SKILL.md
```

### Ovid Notes

Ovid is more session-driven than ScienceDirect. Search URLs are not the most stable API. These skills therefore prefer the Ovid Advanced Search command line inside the active browser session. Ovid's documented syntax supports field-qualified terms such as `.ti.`, `.ab.`, `.mp.`, Boolean operators, `adjN`, truncation with `$` or `*`, database switching with `..c/<dbshortcode>` / `use <dbshortcode>`, and year limits such as `..l/5 yr=2020-2024`.

No skill stores passwords or tokens. If Ovid redirects to an institution login page, the agent pauses and asks the user to authenticate in the browser.

---

<a id="中文"></a>

## 中文 (Chinese)

### 前提条件

- Claude Code 命令行工具
- Chrome 浏览器
- Chrome DevTools MCP 服务器
- 机构 Ovid 访问权限（OpenAthens/Shibboleth/EZProxy/WebVPN）或已登录的个人/机构 Ovid 会话
- Zotero 桌面端（可选，用于导入文献）
- Python 3（可选，用于 Zotero 辅助脚本）

### 技能列表

| 技能 | 描述 | 调用示例 |
|-------|-------------|------------|
| `ovid-login` | 打开 Ovid，检测登录/会话状态，并在需要时等待手动进行机构认证 | `/ovid-login` |
| `ovid-database-select` | 选择 MEDLINE, Embase, PsycINFO, Journals@Ovid 或其他 Ovid 资源 | `/ovid-database-select MEDLINE Embase` |
| `ovid-search` | 在所选 Ovid 数据库中进行基础关键词搜索 | `/ovid-search sepsis acute kidney injury` |
| `ovid-advanced-search` | 使用字段、年份、作者、期刊、DOI/PMID 和限定条件构建并运行 Ovid 命令行搜索 | `/ovid-advanced-search title: sepsis author: Singer year: 2020-2025` |
| `ovid-parse-results` | 将当前 Ovid 结果页面解析为结构化记录 | 内部调用 |
| `ovid-navigate-pages` | 翻页、更改页面大小、排序或切换显示格式 | `/ovid-navigate-pages next` |
| `ovid-record-detail` | 从 Ovid 记录页面提取完整元数据 | `/ovid-record-detail 3` |
| `ovid-export` | 将所选/当前 Ovid 记录导出为 RIS/BibTeX/文本或推送到 Zotero | `/ovid-export selected format: ris` |
| `ovid-download` | 使用活跃浏览器会话打开/下载可访问的 Ovid PDF 或 HTML 全文 | `/ovid-download 3` |

### 智能体 (Agent)

`ovid-researcher` 负责协调所有技能。它遵循以下工作流：

1. 登录/会话检查
2. 数据库选择
3. 搜索或高级搜索
4. 解析结果
5. 记录详情提取
6. 导出或下载

### 安装 Chrome DevTools MCP

```bash
claude mcp add chrome-devtools -- npx -y chrome-devtools-mcp@latest
```

推荐的防检测配置：

```json
{
  "mcvServers": {
    "chrome-devtools": {
      "command": "npx",
      "args": [
        "-y",
        "chrome-devtools-mcp@latest",
        "--ignoreDefaultChromeArg=--enable-automation",
        "--ignoreDefaultChromeArg=--disable-infobars",
        "--chromeArg=--disable-blink-features=AutomationControlled"
      ]
    }
  }
}
```

### 安装此技能包

从此仓库安装：

```bash
mkdir -p .claude
cp -r skills agents .claude/
```

或复制到现有的 Claude Code 项目中：

```bash
cp -r D:/AIcodex/ovid-skills/skills your-project/.claude/skills
cp -r D:/AIcodex/ovid-skills/agents your-project/.claude/agents
```

### 项目结构

```text
agents/
└── ovid-researcher.md
skills/
├── ovid-login/SKILL.md
├── ovid-database-select/SKILL.md
├── ovid-search/SKILL.md
├── ovid-advanced-search/SKILL.md
├── ovid-parse-results/SKILL.md
├── ovid-navigate-pages/SKILL.md
├── ovid-record-detail/SKILL.md
├── ovid-export/
│   ├── SKILL.md
│   └── scripts/push_to_zotero.py
└── ovid-download/SKILL.md
```

### Ovid 注意事项

Ovid 比 ScienceDirect 更依赖会话。搜索 URL 不是最稳定的 API。因此，这些技能倾向于在活跃浏览器会话中使用 Ovid 高级搜索命令行（Advanced Search command line）。Ovid 文档支持的语法包括字段修饰符（如 `.ti.`, `.ab.`, `.mp.`）、布尔运算符、`adjN`、截词符（`$` 或 `*`）、数据库切换（`..c/<dbshortcode>` / `use <dbshortcode>`）以及年份限制（如 `..l/5 yr=2020-2024`）。

本技能包不会存储任何密码或令牌。如果 Ovid 重定向到机构登录页，智能体会暂停并请求用户在浏览器中完成认证。

### 参考

- 参考实现模式: https://github.com/cookjohn/sd-skills
- Ovid 高级搜索帮助: https://site.ovid.com/site/help/documentation/osp/en/Content/advanced.htm
- Ovid 高级搜索技巧: https://site.ovid.com/site/help/documentation/osp/en/Content/syntax.htm


## License

MIT
