# Fast LLM Texts Generator

> 一个自动化工具，为 GitHub 仓库生成 AI 驱动的代码库索引和文件摘要

## 💡 为什么需要这个工具？

在生成式 AI 时代，**代码库索引（Codebase Indexing）**变得至关重要。它使 AI 辅助编程工具能够根据用户需求快速检索相关代码片段，在编辑器中提供精准的上下文信息。

**传统方案的局限性**：像 Cursor 这样的 AI 编辑器通过预处理、向量嵌入和语义检索来获取代码上下文，但这种方法存在一些局限性。

**新的解决方案**：研究表明，使用 **`llms.txt` + 传统搜索工具（grep/find）** 配合 Agent 多轮工具调用的方式，在代码场景中的效果显著超过传统 RAG（检索增强生成）方法。

![llms.txt vs RAG 对比](img.png)

**本项目的目标**：
- 🤖 自动为 GitHub 仓库中的所有文件生成 AI 驱动的摘要
- 🕷️ 使用 Crawl4AI 高效爬取仓库文件
- 🧠 基于 OpenAI Agent SDK 构建 Summary Agent 进行智能总结
- 📄 输出标准化的 `llms.txt` 格式（JSON + 树形 Markdown）

## 🚀 功能特性

- **🔍 多源爬取**：支持 Crawl4AI 和 Jina 从任何公开 GitHub 仓库提取文件
- **🤖 智能摘要**：使用 OpenAI Agent SDK 为每个文件生成精准的一句话描述
- **🎯 智能过滤**：自动忽略常见无用文件（`__pycache__`、`node_modules`、`.git` 等）
- **📂 灵活配置**：支持指定特定分支和目录路径
- **📊 多格式输出**：
  - JSON 格式的文件路径和描述
  - 树形结构的可视化 Markdown
- **⚡ 高性能**：并发处理，可配置并发限制
- **🔄 容错机制**：自动重试失败请求

## 📋 前置要求

- Python 3.11+
- LLM API 密钥（OpenAI 或兼容 API）
- GitHub Token（可选，用于提高 API 速率限制）
- Jina API Key（可选，用于使用 Jina 爬虫）

## 🔧 安装

### 1. 创建 Conda 环境

```bash
conda create -n fast_llms_txt_generator python=3.11
conda activate fast_llms_txt_generator
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 安装 Crawl4AI（必需）

```bash
# 安装包
pip install -U crawl4ai

# 运行安装后设置
crawl4ai-setup

# 验证安装
crawl4ai-doctor
```

## ⚙️ 配置

设置环境变量：

```bash
export LLM_API_KEY="your-openai-api-key"
export LLM_API_BASE="https://api.openai.com/v1"
export GITHUB_TOKEN="your-github-token"  # 可选但推荐
export JINA_API_KEY="your-jina-api-key"  # 可选
```

或在代码中设置：

```python
import os
os.environ['LLM_API_KEY'] = "your-api-key"
os.environ['LLM_API_BASE'] = "https://api.openai.com/v1"
```

## 📖 使用方法

### 基础示例

```python
import asyncio
from tools.crawl_tools import Crawl_4ai
from generator import FastLLMSTxTGenerator

async def main():
    # 初始化生成器
    generator = FastLLMSTxTGenerator(crawler=Crawl_4ai)
    
    # 执行分析
    await generator.execute(
        repo_url="https://github.com/username/repository",
        branch="main",
        base_path="",  # 空字符串表示整个仓库
        output_dir="./output"
    )

if __name__ == "__main__":
    asyncio.run(main())
```

### 高级配置

```python
from tools.urls_filter import GitHubFileExtractor
from core.session import Session

# 自定义忽略模式
session = Session()
extractor = GitHubFileExtractor(
    session=session,
    repo_url="https://github.com/username/repo",
    branch="main",
    base_path="src",  # 只分析 'src' 目录
    ignore_patterns=[  # 自定义忽略规则
        '__pycache__',
        '.pyc',
        'test_',
        '.env'
    ]
)
```

### 禁用忽略模式

```python
# 使用空列表禁用所有忽略模式
extractor = GitHubFileExtractor(
    session=session,
    repo_url="https://github.com/username/repo",
    ignore_patterns=[]  # 分析所有文件
)
```

## 📁 输出文件

工具在指定目录生成三个文件：

### 1. `all_files.json`
仓库文件的完整元数据列表
```json
{
  "files_info": [
    {
      "path": "src/main.py",
      "sha": "abc123...",
      "size": 1024,
      "download_url": "https://raw.githubusercontent.com/..."
    }
  ]
}
```

### 2. `llms_txt.json`
AI 生成的文件摘要
```json
{
  "llms_txt": [
    {
      "file_path": "src/main.py",
      "file_description": "应用程序入口点，负责初始化和命令行参数处理"
    }
  ]
}
```

### 3. `llms_txt_tree.md`
树形结构可视化
```
# 📚 项目结构与 LLM 描述

.
├── src/
│   ├── main.py  # 应用程序入口点
│   ├── utils.py  # 数据处理工具函数
│   └── config/
│       └── settings.py  # 配置管理模块
└── README.md  # 项目文档
```

## 🎯 默认忽略模式

- `__pycache__` - Python 缓存目录
- `.pyc`、`.pyo`、`.pyd` - Python 编译文件
- `.so`、`.dll`、`.dylib` - 编译库
- `.egg-info` - Python 包元数据
- `.git`、`.gitignore` - Git 相关文件
- `.DS_Store` - macOS 系统文件
- `node_modules` - Node.js 依赖
- `.idea`、`.vscode` - IDE 配置文件
- `__MACOSX` - macOS 归档文件

## 🛠️ 自定义配置

### 更改 LLM 模型

编辑 `core/env.py`：
```python
llm_main_model: str = "gpt-4o"  # 或其他模型
```

### 调整并发数

编辑 `llm_agents/summary_agent.py`：
```python
class SummaryAgent:
    MAX_CONCURRENT_PROCESSES = 10  # 根据 API 限制调整
```

## 📊 性能特点

- ⚡ 并发处理提升速度
- 🎚️ 可配置并发限制
- 🔄 自动重试机制
- 🌲 高效树构建算法

## 🐛 故障排除

### API 速率限制
如果遇到 GitHub API 限制：
```bash
export GITHUB_TOKEN="your-github-token"
```

### LLM 超时
在 `summary_agent.py` 中调整超时或减少并发数

## 📝 许可证

详见 [LICENSE](LICENSE) 文件

## 🤝 贡献

欢迎提交 Pull Request！

## 📚 参考资料

(https://mp.weixin.qq.com/s/Ppk9KYi9XducDzKYTaGvtw)
(https://blog.csdn.net/i042416/article/details/145438638)
(https://www.youtube.com/watch?v=_IlTcWciEC4) 