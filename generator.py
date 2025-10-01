import os
from typing import Type, List
from models.github_model import GithubFilesInFo
from tools.crawl_tools import Crawl_4ai, Crawl_base
from tools.urls_filter import GitHubFileExtractor
from core.session import Session
from llm_agents.summary_agent import SummaryAgent
from models.file_model import FileInfo, FilesInfo
from models.llm_txt_model import LLMTxt, LLMSingleResult
from llm.clients import get_openai_async_client_instance


class FastLLMSTxTGenerator:

    def __init__(self, crawler: Type[Crawl_base]):

        self.session = Session()
        # self.session.client = get_openai_async_client_instance(self.session)
        self.github_token = os.getenv('GITHUB_TOKEN')
        self.crawler = crawler(self.session)
        self.summary_agent = SummaryAgent(self.session)

    async def execute(self, repo_url: str, branch: str, base_path: str = "", output_dir: str = "./output"):

        # Initialize GitHub file extractor
        github_file_extractor = GitHubFileExtractor(
            session=self.session,
            repo_url=repo_url,
            base_path=base_path,
            branch=branch
        )

        # Create output directory if it doesn't exist
        if not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        # Fetch all files from GitHub API
        github_files_info = github_file_extractor.get_all_files_api()
        self.session.logger.info(f"📊 Found {len(github_files_info.files_info)} files via API")

        # Get file contents
        files_info = await self.get_all_file_contents(github_files_info)

        # Save all files metadata
        self.session.logger.info("\n💾 Saving result files...")
        github_file_extractor.save_file_list(github_files_info, f'{output_dir}/all_files.json', 'json')
        
        # Process files with LLM and generate summaries
        llms_txt = await self.process_all_content(files_info)
        
        # Save LLM results
        self.session.logger.info("\n💾 Saving LLM text files...")
        github_file_extractor.save_file_list(llms_txt, f'{output_dir}/llms_txt.json', 'json')
        
        # Generate tree-structured markdown
        self.dict_to_tree_markdown(llms_txt, f"{output_dir}/llms_txt_tree.md")

    async def get_all_file_contents(self, github_files_info: GithubFilesInFo) -> FilesInfo:
        # Collect all download URLs
        to_process = []
        for file_info in github_files_info.files_info:
            to_process.append(file_info.download_url)

        # Batch crawl all URLs
        results = await self.crawler.batch_simple_crawl(to_process)

        # Build file info list with contents
        files_info_list = []
        for index, file_info in enumerate(github_files_info.files_info):
            file_info.file_content = results[index]
            files_info_list.append(FileInfo(file_name=file_info.path, file_content=file_info.file_content))

        files_info = FilesInfo(files_info=files_info_list)
        return files_info

    async def process_all_content(self, files_info: FilesInfo) -> LLMTxt:
        return await self.summary_agent.batch_summary(files_info)

    def _build_tree_structure(self, files_data: List[LLMSingleResult]):

        tree = {}

        for item in files_data:
            file_path = item.file_path
            description = item.file_description

            parts = file_path.split('/')
            current = tree

            # Build directory structure
            for i, part in enumerate(parts):
                if part not in current:
                    is_file = (i == len(parts) - 1)
                    current[part] = {
                        '_is_file': is_file,
                        '_description': description if is_file else '',
                        '_children': {}
                    }
                current = current[part]['_children']

        return tree

    def _generate_tree_lines(self, tree, prefix='', is_last=True):

        lines = []
        items = sorted(tree.items())

        for idx, (name, data) in enumerate(items):
            is_last_item = (idx == len(items) - 1)

            # Connector for current node
            connector = '└── ' if is_last_item else '├── '

            # Generate current line
            if data['_is_file']:
                # File
                line = f"{prefix}{connector}{name}"
                if data['_description']:
                    line += f"  # {data['_description']}"
                lines.append(line)
            else:
                # Directory
                lines.append(f"{prefix}{connector}{name}/")

                # Recursively process child nodes
                if data['_children']:
                    # Prefix for child nodes
                    new_prefix = prefix + ('    ' if is_last_item else '│   ')
                    child_lines = self._generate_tree_lines(data['_children'], new_prefix, is_last_item)
                    lines.extend(child_lines)

        return lines

    def dict_to_tree_markdown(self, data: LLMTxt, output_file: str):

        files_data = data.llms_txt
        print(files_data)

        # Build tree structure
        tree = self._build_tree_structure(files_data)

        # Generate tree text lines
        lines = ['.\n']
        lines.extend(self._generate_tree_lines(tree))

        # Write to Markdown file
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('# 📚 Project Structure with LLM Descriptions\n\n')
            f.write('\n'.join(lines))

        self.session.logger.info(f"✅ Tree structure saved to: {output_file}")
        self.session.logger.info(f"📊 Total files: {len(files_data)}")








