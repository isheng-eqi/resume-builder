# resume-builder

Claude Code Skill — 从零生成精美简历 PDF。

> **Claude 负责理解、决策、定制。HTML+CSS 负责视觉。Playwright 负责输出 PDF。**

## 核心能力

- 🧠 **多源信息采集**：自动读取个人 docx → 扫描技术笔记目录 → 解析工具目录 → 拉取 GitHub 项目
- 🎨 **极简 Apple 风格**：白底 + 系统原生字体 + 细线分隔 + A4 精准排版
- 📦 **一键出 PDF**：Playwright 无头 Chromium 渲染，处理 Windows 中文文件名问题
- 🔄 **迭代友好**：HTML 源文件可编辑，改完重新渲染即可

## 执行流程

```
① 信息采集（4路并行）→ ② 内容规划 → ③ HTML 设计 → ④ PDF 渲染 → ⑤ 用户反馈 · 迭代
```

## 目录结构

```
resume-builder/
├── skill.md                        # Skill 主文件（含完整执行指令）
├── scripts/
│   └── generate_pdf.py             # HTML → A4 PDF（Playwright）
├── templates/
│   ├── base.html                   # 极简模板（Mustache 风格占位符）
│   └── example_王炳晟.html         # 实际产出示例
└── README.md
```

## 快速开始

1. 将此 skill 安装到 Claude Code 的 skills 目录
2. 对 Claude 说：**"帮我生成简历"**
3. 提供你的 docx 文件路径、GitHub 用户名等信息
4. Claude 自动采集 → 生成 HTML → 渲染 PDF

## 技术细节

### 为什么不用 WeasyPrint？

Windows 上 WeasyPrint 依赖 GTK 动态库（`libgobject-2.0-0.dll`），装不上。Playwright 自带 Chromium，零额外依赖。

### PDF 中文文件名

Playwright 的 `page.pdf(path=含中文路径)` 在 Windows 上会因 GBK 编码问题失败。本 skill 使用「ASCII 临时名 + os.rename」的两步策略解决。

### 信息采集可靠性

- WPS 生成的 docx 文本在 XML 中被 `w:r`/`w:proofErr` 打散，使用 `re.split(r'</?w:t[^>]*>', content)` 逐段提取比 `re.findall` 更可靠
- GitHub API 返回的 `description` 常为空，自动回退到 README 摘要或仓库名推断

## 依赖

- Python >= 3.10
- Playwright（`pip install playwright && playwright install chromium`）

## 产出示例

![简历示例](templates/example_王炳晟.html)

参考 `templates/example_王炳晟.html` — 一份完整的 2 页网络安全 + AI Agent 开发方向简历。
