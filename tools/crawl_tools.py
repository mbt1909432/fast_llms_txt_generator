import asyncio
from abc import abstractmethod
from asyncio import Semaphore, create_task, gather
from crawl4ai import AsyncWebCrawler, CacheMode, CrawlerRunConfig
import aiohttp
import os
from core.session import Session


class Crawl_base:
    """
    Base class for web crawlers
    
    Provides abstract methods for crawling web content
    """
    MAX_CONCURRENT_PROCESSES = 10

    def __init__(self, session: Session):
        self.semaphore = Semaphore(self.MAX_CONCURRENT_PROCESSES)
        self.session = session

    @abstractmethod
    async def simple_crawl(self, url: str) -> str:
        """Process URL links, classify as PDF, Word, HTML, etc."""
        pass
    
    async def local_crawl(self, path: str) -> str:
        """Crawl local files"""
        pass

    async def batch_simple_crawl(self, urls: list) -> list:
        """Batch crawl multiple URLs"""
        pass

    async def batch_local_crawl(self, paths: list) -> list:
        """Batch crawl multiple local files"""
        pass


class Crawl_4ai(Crawl_base):
    """
    Crawler implementation using crawl4ai library
    
    Supports web pages, PDFs, and other document formats
    """
    MAX_CONCURRENT_PROCESSES = 5

    def __init__(self, session: Session, page_timeout=180000, cache_mode=CacheMode.BYPASS):
        super().__init__(session=session)
        self.crawler_run_config = CrawlerRunConfig(
            page_timeout=page_timeout,
            cache_mode=cache_mode,
            pdf=True  # Enable PDF generation
        )

    async def simple_crawl(self, url: str) -> str:
        """
        Perform a simple crawl of a URL using AsyncWebCrawler
        
        Supports PDF and Word documents
        
        Args:
            url: URL to crawl
        
        Returns:
            str: Raw content from the webpage or document in Markdown format
        """
        # Use AsyncWebCrawler to handle web pages
        try:
            async with AsyncWebCrawler() as crawler:
                result = await crawler.arun(url=url, config=self.crawler_run_config)
                raw_markdown = result.markdown
                self.session.logger.info(f"Content length={len(raw_markdown)} for URL={url}")
                
                if not raw_markdown.strip():
                    self.session.logger.warning(f"Empty content: {url}")
                    return ""
                    
                return raw_markdown
                
        except Exception as e:
            self.session.logger.error(f"Crawl error: {str(e)}, URL: {url}")
            return ""

    async def batch_simple_crawl(self, urls: list) -> list:
        """
        Batch crawl multiple URLs concurrently
        
        Args:
            urls: List of URLs to crawl
        
        Returns:
            list: List of crawled content in same order as input URLs
        """
        # Define wrapper function with semaphore for concurrency control
        async def sem_task(link):
            async with self.semaphore:
                # Create task for each link and return result
                return await self.simple_crawl(link)

        # Create all tasks and execute concurrently
        tasks = [create_task(sem_task(link)) for link in urls]
        
        # Wait for all tasks to complete and return results
        results = await gather(*tasks)
        
        # Return results in same order as input links
        return list(results)


class Crawl_jina(Crawl_base):
    """
    Crawler using Jina AI Reader API
    
    Jina AI Reader is a modern web scraping API that can handle various web content,
    including dynamic content and JavaScript-rendered pages
    """
    
    def __init__(self, api_key=None):
        """
        Initialize Jina crawler
        
        Args:
            api_key: Jina API key, if not provided will be fetched from environment variable
        """
        super().__init__()
        self.api_key = api_key or os.environ.get("JINA_API_KEY")
        
        if not self.api_key:
            self.session.logger.warning(
                "No Jina API key provided, please set JINA_API_KEY environment variable or provide during initialization"
            )
            
        self.api_url = "https://r.jina.ai/"
        
    async def simple_crawl(self, url: str) -> str:
        """
        Crawl webpage content using Jina API
        
        Reference: https://jina.ai/reader/
        
        Args:
            url: URL to crawl
        
        Returns:
            str: Webpage content in Markdown format
        """
        # Build request headers and body
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {"url": url}

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self.api_url, headers=headers, json=payload) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        self.session.logger.error(error_text)
                        return f"Crawl failed: HTTP {response.status}"
                    
                    data = await response.json()
                    
                    # Check API response
                    if data.get("code") != 200 or "data" not in data:
                        self.session.logger.error(f"Jina API error: {data}, URL: {url}")
                        return f"Crawl failed: API error {data.get('status')}"
                    
                    # Extract content
                    content = data["data"].get("content", "")
                    title = data["data"].get("title", "")
                    description = data["data"].get("description", "")
                    metadata = data["data"].get("metadata", {})
                    
                    # Compose Markdown format
                    markdown_content = f"# {title}\n\n"
                    if description:
                        markdown_content += f"{description}\n\n"
                    markdown_content += content

                    for key, value in metadata.items():
                        # Convert list to comma-separated string, other types to string directly
                        if isinstance(value, list):
                            str_value = ", ".join(map(str, value))
                        else:
                            str_value = str(value)
                        markdown_content += f"\n{key}: {str_value}"
                    
                    # Log token usage
                    tokens_used = data.get("meta", {}).get("usage", {}).get("tokens", 0)
                    self.session.logger.info(
                        f"Jina crawl success: URL={url}, Content length={len(markdown_content)}, tokens={tokens_used}"
                    )
                    return markdown_content
                    
        except Exception as e:
            self.session.logger.error(f"Jina crawl exception: {str(e)}, URL: {url}")
            return f"Crawl failed: {str(e)}"

    async def local_crawl(self, path: str) -> str:
        """
        Crawl local file using Jina API
        
        Reads file, converts to base64, and sends to Jina API
        
        Args:
            path: Local file path
        
        Returns:
            str: File content in Markdown format
        """
        try:
            import base64
            
            # Check if file exists
            if not os.path.exists(path):
                return f"File not found: {path}"
            
            # Read file and convert to base64
            with open(path, 'rb') as f:
                file_content = f.read()
                file_base64 = base64.b64encode(file_content).decode('utf-8')
            
            # Build request headers and body
            headers = {
                "Accept": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "url": "local_file",  # Placeholder, using local file
                "pdf": file_base64
            }
            
            # Send request to Jina API
            async with aiohttp.ClientSession() as session:
                async with session.post(self.api_url, headers=headers, json=payload) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        self.session.logger.error(
                            f"Jina API request failed: HTTP {response.status}, File: {path}, Error: {error_text}"
                        )
                        return f"File processing failed: HTTP {response.status}"
                    
                    data = await response.json()
                    
                    # Check API response
                    if data.get("code") != 200 or "data" not in data:
                        self.session.logger.error(f"Jina API error: {data}, File: {path}")
                        return f"File processing failed: API error {data.get('status')}"
                    
                    # Extract title and content
                    title = data["data"].get("title", f"File: {os.path.basename(path)}")
                    content = data["data"].get("content", "")
                    description = data["data"].get("description", "")
                    
                    # Compose Markdown format
                    markdown_content = f"# {title}\n\n"
                    if description:
                        markdown_content += f"{description}\n\n"
                    markdown_content += content
                    
                    # Log token usage
                    tokens_used = data.get("meta", {}).get("usage", {}).get("tokens", 0)
                    self.session.logger.info(
                        f"Jina file processing success: File={path}, Title={title}, Content length={len(content)}, tokens={tokens_used}"
                    )
                    
                    return markdown_content
                    
        except Exception as e:
            self.session.logger.error(f"File processing exception: {str(e)}, File: {path}")
            return f"File processing failed: {str(e)}"

    async def batch_simple_crawl(self, urls: list) -> list:
        """
        Batch crawl multiple URLs concurrently
        
        Args:
            urls: List of URLs to crawl
        
        Returns:
            list: List of crawled content in same order as input URLs
        """
        # Define wrapper function with semaphore for concurrency control
        async def sem_task(link):
            async with self.semaphore:
                # Create task for each link and return result
                return await self.simple_crawl(link)

        # Create all tasks and execute concurrently
        tasks = [create_task(sem_task(link)) for link in urls]
        
        # Wait for all tasks to complete and return results
        results = await gather(*tasks)
        
        # Return results in same order as input links
        return list(results)


