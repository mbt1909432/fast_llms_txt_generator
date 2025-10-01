# Fast LLM Texts Generator

> An automated tool that generates AI-powered codebase indexes and file summaries for GitHub repositories

## 💡 Why This Tool?

In the era of generative AI, **Codebase Indexing** has become crucial. It enables AI-assisted programming tools to quickly retrieve relevant code snippets based on user needs, providing precise contextual information in editors.

**Limitations of Traditional Approaches**: AI editors like Cursor use preprocessing, vector embeddings, and semantic retrieval to obtain code context, but this approach has some limitations.

**A New Solution**: Research shows that using **`llms.txt` + traditional search tools (grep/find)** combined with Agent multi-turn tool calls significantly outperforms traditional RAG (Retrieval-Augmented Generation) methods in code scenarios.

![llms.txt vs RAG Comparison](img.png)

**Project Goals**:
- 🤖 Automatically generate AI-powered summaries for all files in GitHub repositories
- 🕷️ Efficiently crawl repository files using Crawl4AI
- 🧠 Build intelligent Summary Agent based on OpenAI Agent SDK
- 📄 Output standardized `llms.txt` format (JSON + tree-structured Markdown)

## 🚀 Features

- **🔍 Multi-Source Crawling**: Support for Crawl4AI and Jina to extract files from any public GitHub repository
- **🤖 Intelligent Summaries**: Use OpenAI Agent SDK to generate precise one-sentence descriptions for each file
- **🎯 Smart Filtering**: Automatically ignore common unwanted files (`__pycache__`, `node_modules`, `.git`, etc.)
- **📂 Flexible Configuration**: Support for specifying specific branches and directory paths
- **📊 Multiple Output Formats**:
  - JSON format with file paths and descriptions
  - Tree-structured visualization in Markdown
- **⚡ High Performance**: Concurrent processing with configurable concurrency limits
- **🔄 Fault Tolerance**: Automatic retry mechanism for failed requests

## 📋 Prerequisites

- Python 3.11+
- LLM API Key (OpenAI or compatible API)
- GitHub Token (optional, for higher API rate limits)
- Jina API Key (optional, for using Jina crawler)

## 🔧 Installation

### 1. Create Conda Environment

```bash
conda create -n fast_llms_txt_generator python=3.11
conda activate fast_llms_txt_generator
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Install Crawl4AI (Required)

```bash
# Install package
pip install -U crawl4ai

# Run post-installation setup
crawl4ai-setup

# Verify installation
crawl4ai-doctor
```

## ⚙️ Configuration

Set environment variables:

```bash
export LLM_API_KEY="your-openai-api-key"
export LLM_API_BASE="https://api.openai.com/v1"
export GITHUB_TOKEN="your-github-token"  # Optional but recommended
export JINA_API_KEY="your-jina-api-key"  # Optional
```

Or set them in code:

```python
import os
os.environ['LLM_API_KEY'] = "your-api-key"
os.environ['LLM_API_BASE'] = "https://api.openai.com/v1"
```

## 📖 Usage

### Basic Example

```python
import asyncio
from tools.crawl_tools import Crawl_4ai
from generator import FastLLMSTxTGenerator

async def main():
    # Initialize generator
    generator = FastLLMSTxTGenerator(crawler=Crawl_4ai)
    
    # Execute analysis
    await generator.execute(
        repo_url="https://github.com/username/repository",
        branch="main",
        base_path="",  # Empty string for entire repository
        output_dir="./output"
    )

if __name__ == "__main__":
    asyncio.run(main())
```

### Advanced Configuration

```python
from tools.urls_filter import GitHubFileExtractor
from core.session import Session

# Custom ignore patterns
session = Session()
extractor = GitHubFileExtractor(
    session=session,
    repo_url="https://github.com/username/repo",
    branch="main",
    base_path="src",  # Only analyze 'src' directory
    ignore_patterns=[  # Custom ignore rules
        '__pycache__',
        '.pyc',
        'test_',
        '.env'
    ]
)
```

### Disable Ignore Patterns

```python
# Use empty list to disable all ignore patterns
extractor = GitHubFileExtractor(
    session=session,
    repo_url="https://github.com/username/repo",
    ignore_patterns=[]  # Analyze all files
)
```

## 📁 Output Files

The tool generates three files in the specified directory:

### 1. `all_files.json`
Complete metadata list of repository files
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
AI-generated file summaries
```json
{
  "llms_txt": [
    {
      "file_path": "src/main.py",
      "file_description": "Application entry point responsible for initialization and command-line argument handling"
    }
  ]
}
```

### 3. `llms_txt_tree.md`
Tree-structured visualization
```
# 📚 Project Structure with LLM Descriptions

.
├── src/
│   ├── main.py  # Application entry point
│   ├── utils.py  # Utility functions for data processing
│   └── config/
│       └── settings.py  # Configuration management module
└── README.md  # Project documentation
```

## 🎯 Default Ignore Patterns

- `__pycache__` - Python cache directories
- `.pyc`, `.pyo`, `.pyd` - Python compiled files
- `.so`, `.dll`, `.dylib` - Compiled libraries
- `.egg-info` - Python package metadata
- `.git`, `.gitignore` - Git-related files
- `.DS_Store` - macOS system files
- `node_modules` - Node.js dependencies
- `.idea`, `.vscode` - IDE configuration files
- `__MACOSX` - macOS archive files

## 🛠️ Customization

### Change LLM Model

Edit `core/env.py`:
```python
llm_main_model: str = "gpt-4o"  # Or other models
```

### Adjust Concurrency

Edit `llm_agents/summary_agent.py`:
```python
class SummaryAgent:
    MAX_CONCURRENT_PROCESSES = 10  # Adjust based on API limits
```

## 📊 Performance

- ⚡ Concurrent processing for speed
- 🎚️ Configurable concurrency limits
- 🔄 Automatic retry mechanism
- 🌲 Efficient tree-building algorithm

## 🐛 Troubleshooting

### API Rate Limits
If you encounter GitHub API limits:
```bash
export GITHUB_TOKEN="your-github-token"
```

### LLM Timeout
Adjust timeout or reduce concurrency in `summary_agent.py`

## 📝 License

See [LICENSE](LICENSE) file for details

## 🤝 Contributing

Pull Requests are welcome!


## 📚 References

(https://mp.weixin.qq.com/s/Ppk9KYi9XducDzKYTaGvtw)
(https://blog.csdn.net/i042416/article/details/145438638)
(https://www.youtube.com/watch?v=_IlTcWciEC4) 