import os
import json
import requests
from pathlib import Path
from typing import List, Dict, Optional
from urllib.parse import urlparse
from core.session import Session
from models.github_model import GithubFilesInFo
from models.llm_txt_model import LLMTxt


class GitHubFileExtractor:
    """GitHub repository file extractor - supports specified base path and branch"""
    
    # Default ignore patterns for files and directories
    DEFAULT_IGNORE_PATTERNS = [
        '__pycache__',
        '.pyc',
        '.pyo',
        '.pyd',
        '.so',
        '.dll',
        '.dylib',
        '.egg-info',
        '.git',
        '.gitignore',
        '.DS_Store',
        'node_modules',
        '.idea',
        '.vscode',
        '__MACOSX',
    ]

    def __init__(
        self,
        session: Session,
        repo_url: str,
        token: Optional[str] = None,
        base_path: str = "",
        branch: str = "main",
        ignore_patterns: Optional[List[str]] = None
    ):
        """
        Initialize GitHub file extractor
        
        Args:
            session: Session object for logging and configuration
            repo_url: GitHub repository URL
            token: GitHub access token (optional)
            base_path: Specified base path, e.g., "src" or "docs/api"
            branch: Branch name, defaults to "main"
            ignore_patterns: List of file/directory patterns to ignore.
                           None uses default list, [] ignores nothing
        """
        self.session = session
        self.repo_url = repo_url.rstrip('/')
        self.token = token
        self.base_path = base_path.strip('/')  # Remove leading/trailing slashes
        self.branch = branch
        
        # Set ignore patterns
        if ignore_patterns is None:
            self.ignore_patterns = self.DEFAULT_IGNORE_PATTERNS
        else:
            self.ignore_patterns = ignore_patterns

        # Parse repository information
        self.owner, self.repo = self._parse_repo_url(repo_url)

        # Set API base URL
        self.api_base = "https://api.github.com"

        # Set request headers
        self.headers = {
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': 'GitHub-File-Extractor'
        }

        if self.token:
            self.headers['Authorization'] = f'token {self.token}'

        # Validate repository and branch existence
        self._validate_repo_and_branch()

    def _parse_repo_url(self, url: str) -> tuple:

        try:
            parsed = urlparse(url)
            path_parts = parsed.path.strip('/').split('/')

            if len(path_parts) >= 2:
                owner = path_parts[0]
                repo = path_parts[1]

                # Remove possible .git suffix
                if repo.endswith('.git'):
                    repo = repo[:-4]

                return owner, repo
            else:
                raise ValueError("Cannot parse owner and repo from URL")

        except Exception as e:
            raise ValueError(f"Invalid GitHub URL: {url}, Error: {e}")

    def _validate_repo_and_branch(self):
        """Validate repository and branch existence"""
        try:
            # Validate repository
            repo_url = f"{self.api_base}/repos/{self.owner}/{self.repo}"
            repo_response = requests.get(repo_url, headers=self.headers)

            if repo_response.status_code == 404:
                raise ValueError(f"Repository not found or no access: {self.owner}/{self.repo}")
            elif repo_response.status_code != 200:
                self.session.logger.warning(f"Cannot verify repository status, code: {repo_response.status_code}")

            # Validate branch
            branch_url = f"{self.api_base}/repos/{self.owner}/{self.repo}/branches/{self.branch}"
            branch_response = requests.get(branch_url, headers=self.headers)

            if branch_response.status_code == 404:
                # Get all branches
                branches_url = f"{self.api_base}/repos/{self.owner}/{self.repo}/branches"
                branches_response = requests.get(branches_url, headers=self.headers)

                if branches_response.status_code == 200:
                    branches = [b['name'] for b in branches_response.json()]
                    self.session.logger.warning(f"Branch '{self.branch}' not found")
                    self.session.logger.info(f"Available branches: {', '.join(branches)}")

                    # If main doesn't exist, try master
                    if self.branch == "main" and "master" in branches:
                        self.session.logger.info("Switching branch from 'main' to 'master'")
                        self.branch = "master"
                    else:
                        raise ValueError(f"Branch '{self.branch}' not found, available: {', '.join(branches)}")
                else:
                    self.session.logger.warning("Cannot fetch branch list")

            self.session.logger.info(f"✅ Repository validated: {self.owner}/{self.repo} (branch: {self.branch})")
            if self.base_path:
                self.session.logger.info(f"📁 Specified base path: {self.base_path}")

        except requests.RequestException as e:
            self.session.logger.error(f"Network error validating repository: {e}")
        except Exception as e:
            self.session.logger.error(f"Validation failed: {e}")

    def get_all_files_api(self, file_extensions: Optional[List[str]] = None) -> GithubFilesInFo:
        self.session.logger.info(f"🔍 使用API方式获取文件 (仓库: {self.owner}/{self.repo}, 分支: {self.branch})")
        if self.base_path:
            self.session.logger.info(f"📁 Base路径: {self.base_path}")

        all_files = []

        try:
            # 使用Git Trees API获取完整的文件树
            tree_url = f"{self.api_base}/repos/{self.owner}/{self.repo}/git/trees/{self.branch}"

            # 获取递归树结构
            params = {'recursive': '1'}
            response = requests.get(tree_url, headers=self.headers, params=params)
            response.raise_for_status()

            tree_data = response.json()

            for item in tree_data.get('tree', []):
                # 只处理文件（不包括目录）
                if item['type'] == 'blob':
                    file_path = item['path']

                    # 应用忽略模式过滤
                    if self.ignore_patterns:
                        should_ignore = False
                        for pattern in self.ignore_patterns:
                            if pattern in file_path:
                                should_ignore = True
                                break
                        if should_ignore:
                            continue

                    # 应用base_path过滤
                    if self.base_path:
                        if not file_path.startswith(self.base_path + '/') and file_path != self.base_path:
                            continue

                    # 应用文件扩展名过滤
                    if file_extensions:
                        file_ext = Path(file_path).suffix.lower()
                        if file_ext not in [ext.lower() for ext in file_extensions]:
                            continue

                    # 构建文件信息
                    file_info = {
                        'path': file_path,
                        'sha': item['sha'],
                        'size': item['size'],
                        'type': 'file',
                        'download_url': f"https://raw.githubusercontent.com/{self.owner}/{self.repo}/{self.branch}/{file_path}",
                        'blob_url': f"{self.repo_url}/blob/{self.branch}/{file_path}",
                        'api_url': item['url']
                    }

                    all_files.append(file_info)

            self.session.logger.info(f"✅ API方式获取到 {len(all_files)} 个文件")
            return GithubFilesInFo(files_info=all_files)

        except requests.RequestException as e:
            self.session.logger.error(f"API请求失败: {e}")
            return GithubFilesInFo(files_info=[])
        except Exception as e:
            self.session.logger.error(f"获取文件时发生错误: {e}")
            return GithubFilesInFo(files_info=[])




    def filter_files(self, files: List[Dict],
                     extensions: Optional[List[str]] = None,
                     include_patterns: Optional[List[str]] = None,
                     exclude_patterns: Optional[List[str]] = None,
                     min_size: int = 0,
                     max_size: Optional[int] = None) -> List[Dict]:
        """
        过滤文件列表

        Args:
            files (List[Dict]): 文件信息列表
            extensions (List[str], optional): 文件扩展名列表
            include_patterns (List[str], optional): 包含模式列表
            exclude_patterns (List[str], optional): 排除模式列表
            min_size (int): 最小文件大小（字节）
            max_size (int, optional): 最大文件大小（字节）

        Returns:
            List[Dict]: 过滤后的文件列表
        """
        filtered_files = []

        for file_info in files:
            file_path = file_info['path']
            file_size = file_info.get('size', 0)

            # 扩展名过滤
            if extensions:
                file_ext = Path(file_path).suffix.lower()
                if file_ext not in [ext.lower() for ext in extensions]:
                    continue

            # 包含模式过滤
            if include_patterns:
                if not any(pattern in file_path for pattern in include_patterns):
                    continue

            # 排除模式过滤
            if exclude_patterns:
                if any(pattern in file_path for pattern in exclude_patterns):
                    continue

            # 文件大小过滤
            if file_size < min_size:
                continue

            if max_size is not None and file_size > max_size:
                continue

            filtered_files.append(file_info)

        return filtered_files

    def save_file_list(self, files: GithubFilesInFo|LLMTxt, output_file: str, format_type: str = 'json'):
        """
        保存文件列表到文件

        Args:
            files (List[Dict]): 文件信息列表
            output_file (str): 输出文件路径
            format_type (str): 输出格式 ('json', 'txt', 'csv', 'markdown')
        """
        try:
            if format_type.lower() == 'json':
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(files.model_dump(), f, indent=2, ensure_ascii=False)

            elif format_type.lower() == 'markdown':
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(f"# 文件列表 - {self.owner}/{self.repo}\n\n")
                    f.write(f"**仓库**: {self.repo_url}\n")
                    f.write(f"**分支**: {self.branch}\n")
                    if self.base_path:
                        f.write(f"**Base路径**: {self.base_path}\n")
                    f.write(f"**总文件数**: {len(files)}\n\n")

                    f.write("| 文件路径 | 大小 | 下载链接 |\n")
                    f.write("|----------|------|----------|\n")

                    for file_info in files:
                        size_str = f"{file_info.get('size', 0)} bytes"
                        download_url = file_info.get('download_url', '')
                        f.write(f"| {file_info['path']} | {size_str} | [下载]({download_url}) |\n")
            else:
                raise ValueError(f"不支持的格式: {format_type}")

            self.session.logger.info(f"✅ 文件列表已保存到: {output_file}")

        except Exception as e:
            self.session.logger.error(f"保存文件列表失败: {e}")

    def get_branches(self) -> List[str]:
        """获取仓库的所有分支"""
        try:
            branches_url = f"{self.api_base}/repos/{self.owner}/{self.repo}/branches"
            response = requests.get(branches_url, headers=self.headers)
            response.raise_for_status()

            branches = [branch['name'] for branch in response.json()]
            return branches

        except Exception as e:
            self.session.logger.error(f"获取分支列表失败: {e}")
            return []



def main():
    """增强版示例用法"""

    # ========== 配置参数 ==========
    repo_url = "https://github.com/mbt1909432/Domain-Memory"

    # TODO: 指定Base路径 - 只获取特定目录下的文件
    base_path = "backend"  # 例如: "src", "docs", "examples", "src/utils" 等
    # base_path = ""   # 空字符串表示整个仓库

    # TODO: 指定分支 - 默认为main，可以改为其他分支
    branch = "main"  # 例如: "main", "master", "develop", "feature/xxx" 等
    # branch = "master"

    # 从环境变量获取GitHub token（可选，但推荐）
    token = os.getenv('GITHUB_TOKEN')

    # ========== 初始化提取器 ==========
    print("🚀 初始化GitHub文件提取器...")
    print(f"📂 仓库: {repo_url}")
    print(f"🌿 分支: {branch}")
    print(f"📁 Base路径: {base_path if base_path else '(根目录)'}")
    print(f"🔑 Token: {'已配置' if token else '未配置'}")
    print("=" * 50)

    try:
        extractor = GitHubFileExtractor(
            session=Session(), # Assuming Session is available globally or passed
            repo_url=repo_url,
            token=token,
            base_path=base_path,
            branch=branch
        )

        # ========== 方法1: 使用API方式获取文件 (推荐) ==========
        print("\n🔍 方法1: 使用GitHub API (推荐)")
        files_api = extractor.get_all_files_api()
        print(f"📊 通过API找到 {len(files_api.files_info)} 个文件")

        # # 过滤Python文件
        # python_files = extractor.filter_files(
        #     files_api,
        #     extensions=['.py'],
        #     exclude_patterns=['__pycache__', '.pyc', 'test_', '_test.py']
        # )
        # print(f"🐍 Python文件数量: {len(python_files)}")


        # ========== 保存结果 ==========
        print("\n💾 保存结果文件...")
        extractor.save_file_list(files_api, 'all_files.json', 'json')
        # extractor.save_file_list(python_files, 'python_files.txt', 'txt')
        # extractor.save_file_list(files_api, 'files_list.md', 'markdown')


        # ========== 分支信息 ==========
        print("🌿 获取所有分支信息...")
        branches = extractor.get_branches()
        if branches:
            print(f"📋 可用分支 ({len(branches)}个): {', '.join(branches)}")

    except ValueError as e:
        print(f"❌ 配置错误: {e}")
        print("\n💡 建议:")
        print("   • 检查仓库URL是否正确")
        print("   • 检查分支名称是否存在")
        print("   • 检查base路径是否正确")
        print("   • 考虑配置GitHub Token以提高API限制")

    except Exception as e:
        print(f"❌ 发生错误: {e}")


if __name__ == "__main__":
    main()