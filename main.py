import asyncio
from tools.crawl_tools import Crawl_4ai, Crawl_base
from generator import FastLLMSTxTGenerator

async def main():
    """
    Main function to execute the Fast LLM Texts Generator
    """
    # ========== Configuration Parameters ==========
    repo_url = "https://github.com/mbt1909432/local-file-search-agent"
    
    # Specify base path - only get files under specific directory
    # base_path = "backend"  # Example: "src", "docs", "examples", "src/utils", etc.
    
    # Specify branch - default is main, can be changed to other branches
    branch = "main"  # Example: "main", "master", "develop", "feature/xxx", etc.
    
    # ========== Initialize Generator ==========
    print("🚀 Initializing GitHub File Extractor...")
    print(f"📂 Repository: {repo_url}")
    print(f"🌿 Branch: {branch}")
    # print(f"📁 Base Path: {base_path if base_path else '(root directory)'}")
    print("=" * 50)
    
    try:
        generator = FastLLMSTxTGenerator(crawler=Crawl_4ai)
        
        await generator.execute(
            repo_url=repo_url,
            # base_path=base_path,
            branch=branch
        )
        
    except Exception as e:
        print(f"❌ Error occurred: {e}")


if __name__ == "__main__":
    asyncio.run(main())