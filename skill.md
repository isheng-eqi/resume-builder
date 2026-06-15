---
name: resume-builder
description: >-
  从零生成精美简历 PDF。自动采集个人信息、技能、项目经历、GitHub 开源项目，
  生成极简风格 HTML 并渲染为 A4 PDF。支持迭代修改。
when_to_use: >-
  用户要求生成/制作/写简历、CV、求职简历时。
  触发："生成简历""帮我做简历""写一份简历""制作CV""生成我的简历"
version: "1.0"
dependencies: "python>=3.10, playwright"
---

# 简历生成器

> **Claude 负责理解、决策、定制。HTML+CSS 负责视觉。Playwright 负责输出 PDF。**
>
> 不做填空题式的模板。每份简历根据实际信息量身定制。

## 执行流程

```
① 信息采集 → ② 内容规划 → ③ HTML 设计 → ④ PDF 渲染 → ⑤ 用户反馈 → 迭代
```

---

## ① 信息采集（3-4 路并行）

每次生成简历前，必须同时采集以下信息源：

### A. 个人文档（如有）
用户可能提供 `.docx` 简历/资料文件。提取文本：
```bash
python -c "
import zipfile, re
with zipfile.ZipFile('文件.docx', 'r') as z:
    with z.open('word/document.xml') as f:
        content = f.read().decode('utf-8')
        parts = re.split(r'</?w:t[^>]*>', content)
        texts = [p.strip() for p in parts[1::2] if p.strip()]
        for t in texts: print(t)
"
```

**常见问题**：docx 的 w:t 标签可能不连续包含完整文本；文本可能在 w:r 层级被打散。如果 w:t 提取不完整，改用 python-docx：
```bash
pip install python-docx
python -c "from docx import Document; [print(p.text) for p in Document('文件.docx').paragraphs]"
```

### B. 学习/技术笔记目录（如有）
用户常有分类目录存放笔记，可从目录结构推断技能领域：
```bash
ls -R "笔记目录"        # 看顶层分类
cat "笔记目录/xxx.txt"   # 抽查关键笔记验证深度
```

### C. 工具目录（如有）
工具目录反映实际操作能力：
```bash
ls "工具目录" | wc -l   # 工具数量
ls "工具目录"            # 工具名称列表
```

### D. GitHub 项目（必做）
```bash
curl -s "https://api.github.com/users/<github用户名>/repos?sort=updated&per_page=50" | python -c "
import json, sys
repos = json.load(sys.stdin)
for r in repos:
    lang = r.get('language') or '-'
    desc = (r.get('description') or '-')[:100]
    stars = r.get('stargazers_count', 0)
    pushed = r['pushed_at'][:10]
    print(f'{r[\"name\"]:30s} | {lang:10s} | ★{stars} | {pushed} | {desc}')
"
```

对有内容的关键仓库，获取 README：
```bash
curl -s "https://api.github.com/repos/<owner>/<repo>/readme" | python -c "
import json,sys,base64
d=json.load(sys.stdin)
print(base64.b64decode(d['content']).decode()[:2000])
"
```

---

## ② 内容规划

根据采集到的信息，由 Claude 决定简历的板块和排序：

### 必选板块
- **Header**：姓名、所在地、电话、邮箱、GitHub
- **开源项目**（如有 GitHub 仓库）：卡片网格，每个含名称/语言/简介/技术标签/链接
- **技能矩阵**：分大类，标签式排列，核心技术高亮
- **教育**：学校 + 学历层次 + 亮点标注（如 211/双一流）

### 可选板块（根据信息决定）
- **个人概述**：1-2 句话总结定位
- **项目经历**：非 GitHub 的研究/实践项目
- **工作/实习经历**
- **证书/资质**
- **语言能力**
- **特质/自我评价**

### 排序原则
- **有 GitHub → 项目置顶**（C 位）。这是最强的信任背书。
- **无 GitHub → 技能/经历置顶**
- 同一板块内按重要性和时间排序

---

## ③ HTML 设计

使用 `templates/base.html` 作为起点模板。

### 设计哲学
- **极简 Apple 风格**：大量留白、细线分隔、系统原生字体栈
- **配色**：白底 + `#1d1d1f` 正文 + `#6e6e73` 次级文字
- **排版**：A4 尺寸 (210mm × 297mm)，单栏布局，左右留白 56px
- **字体**：`-apple-system, 'PingFang SC', 'Microsoft YaHei', sans-serif`
- **无图无图标**：纯排版，打印友好

### 技术要点
- `@page { size: A4; margin: 0; }` 确保打印为 A4
- `@media print { body { background: #fff; } .page { box-shadow: none; } }` 打印时去阴影
- 项目卡片用 CSS Grid `grid-template-columns: 1fr 1fr`
- 技能用 inline flex-wrap 标签流
- 时间线用 `border-left: 1px solid` 左侧细线

### 重写模板
每次根据实际内容从头写 HTML，**不用填充模板**。用 `templates/base.html` 作为 CSS 参考，但内容和板块编排完全自定义。

---

## ④ PDF 渲染

### 使用 Playwright（Windows 首选）

WeasyPrint 在 Windows 上需要 GTK 动态库，大概率报错：
```
OSError: cannot load library 'libgobject-2.0-0'
```
**不要尝试修 WeasyPrint，直接用 Playwright。**

```bash
python -c "
import os
from playwright.sync_api import sync_playwright

html_path = 'C:/Users/HI/Desktop/resume_xxx.html'

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    # URL-encode the path to handle Chinese characters
    page.goto('file:///' + html_path.replace(os.sep, '/'), wait_until='networkidle')
    page.pdf(
        path='C:/Users/HI/Desktop/resume_output.pdf',
        format='A4',
        print_background=True,
        margin={'top':'0','bottom':'0','left':'0','right':'0'}
    )
    browser.close()
print('PDF saved')
"
```

### ⚠️ Windows 文件名编码问题

Playwright 的 `page.pdf(path=...)` 写入含中文字符的路径时会失败（GBK 编码兼容问题）。

**解决方案**：
1. 先用纯 ASCII 文件名输出：`wbs_resume_v2.pdf`
2. 然后用 `os.remove()` + `os.rename()` 改为中文名

```bash
python -c "
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto('file:///C:/Users/HI/Desktop/resume_xxx.html', wait_until='networkidle')
    page.pdf(path='C:/Users/HI/Desktop/tmp_resume.pdf', format='A4', print_background=True, margin={'top':'0','bottom':'0','left':'0','right':'0'})
    browser.close()

# Rename to proper Chinese name
old = r'C:\Users\HI\Desktop\简历_姓名.pdf'
new = r'C:\Users\HI\Desktop\tmp_resume.pdf'
try: os.remove(old)
except: pass
os.rename(new, old)
print('Done')
"
```

### ⚠️ 若旧 PDF 被占用

如果删除旧 PDF 报 `PermissionError`，说明用户打开了它。关闭后再生成，或先用临时文件名输出，提示用户关闭后手动改名。

---

## ⑤ 迭代修改

简历本质是迭代产品。每次用户提出修改需求：
1. 定位修改点（CSS 样式 or 文本内容）
2. 编辑 HTML 源文件
3. 重新生成 PDF
4. 确认结果

**关键原则**：HTML 是源文件，PDF 是产物。始终编辑 HTML 再渲染，不要直接改 PDF。

---

## 信息采集检查清单

开始生成前，确认以下信息来源：

| 来源 | 命令/方法 | 提取内容 |
|------|-----------|----------|
| 个人 docx | python 解压 XML 提取 w:t | 姓名/电话/邮箱/地址/学历/经历 |
| 技术笔记目录 | `ls -R` + 抽查关键文件 | 技术方向/研究深度/知识覆盖 |
| 工具目录 | `ls` + 计数 | 工具栈/实战能力 |
| GitHub API | `curl api.github.com/users/<name>/repos` | 开源项目/语言/简介/星标 |
| 用户口述 | 对话中直接询问缺失信息 | 学校全称/专业/期望岗位 |

---

## 常见坑

1. **docx 文本提取不完整**：WPS 生成的 docx 文本在 XML 中被 w:r/w:proofErr 等标签打散，`re.split(r'</?w:t[^>]*>', content)` 比 `re.findall(r'<w:t>(.*?)</w:t>')` 更可靠
2. **WeasyPrint 在 Windows 上不可用**：直接用 Playwright
3. **中文文件名 PDF 写入失败**：先 ASCII 名再 rename
4. **PDF 文件被占用**：先删后写，删失败则用新文件名
5. **GitHub API 的 description 可能为空**：空时从 README 提取或根据仓库名推断
