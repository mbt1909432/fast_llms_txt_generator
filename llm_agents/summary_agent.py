import asyncio
from asyncio import Semaphore, create_task, gather
from tenacity import retry, stop_after_attempt, retry_if_exception_type
from agents import (
    Agent,
    Runner,
)
from pydantic import BaseModel

from core.session import Session
from models.file_model import FileInfo, FilesInfo
from models.llm_txt_model import LLMTxt, LLMSingleResult


class SummaryCheckerOutput(BaseModel):
    """Pydantic model for validating LLM summary output"""
    one_sentence_summary: str


class ParseError(Exception):
    """Raised when LLM output cannot be parsed as valid JSON"""
    pass


class EmptyError(Exception):
    """Raised when LLM returns an empty summary"""
    pass


class SummaryAgent:
    MAX_CONCURRENT_PROCESSES = 10

    def __init__(self, session: Session):
        """
        Initialize the Summary Agent.
        
        Args:
            session: Session object containing API configuration and logging
        """
        self.semaphore = Semaphore(self.MAX_CONCURRENT_PROCESSES)
        self.session = session
        
        # Configure the LLM agent with instructions and output schema
        self.agent = Agent(
            name="Summary Assistant",
            instructions="""
You will be provided with file content. Analyze the file and generate a concise one-sentence summary that describes:
- What the file is intended to accomplish
- Key features or operations
- The overall goal or outcome

Provide your one sentence summary.
            """,
            model=self.session.working_env.llm_main_model,
            output_type=SummaryCheckerOutput,
        )

    @retry(
        stop=stop_after_attempt(10),
        retry=retry_if_exception_type((ParseError, EmptyError))
    )
    async def single_summary(self, file_info: FileInfo) -> LLMSingleResult:
        # Return empty description for files with no content
        if not file_info.file_content:
            return LLMSingleResult(file_path=file_info.file_name, file_description="")

        try:
            # Run the agent to generate summary
            result = await Runner.run(self.agent, file_info.file_content)
            
            # Validate the result is in expected format
            if not isinstance(result.final_output, SummaryCheckerOutput):
                raise ParseError("LLM output is not in expected format")

            if not result.final_output.one_sentence_summary:
                raise EmptyError("LLM returned empty summary")
                
            # Extract the summary text
            summary_text = result.final_output.one_sentence_summary
            
        except Exception as e:
            self.session.logger.error(f"Error: {e}")
            raise  # Re-raise to trigger retry decorator
        
        return LLMSingleResult(file_path=file_info.file_name, file_description=summary_text)

    async def batch_summary(self, file_info_list: FilesInfo) -> LLMTxt:
        # Define wrapper function with semaphore for concurrency control
        async def sem_task(file_info: FileInfo):
            async with self.semaphore:
                # Create task for each file and return result
                return await self.single_summary(file_info)

        # Create all tasks and execute concurrently
        tasks = [create_task(sem_task(file_info)) for file_info in file_info_list.files_info]
        
        # Wait for all tasks to complete and collect results
        results = await gather(*tasks)
        
        # Return results in same order as input
        results = LLMTxt(llms_txt=list(results))

        return results


async def main():
    """
    Test function demonstrating SummaryAgent usage.
    
    Creates sample Python files and generates summaries for them.
    """
    # Sample file 1: Basic Python functions
    f = FileInfo(file_name="test.py", file_content="""def greet(name: str) -> str:
        return f"Hello, {name}!"

    def calculate_average(numbers: list) -> float:
        if not numbers:
            return 0.0
        return sum(numbers) / len(numbers)

    def main():
        # Demonstrate function calls
        print(greet("World"))

        # Demonstrate list and loop
        numbers = [10, 20, 30, 40, 50]
        print(f"Numbers: {numbers}")

        # Demonstrate average calculation
        avg = calculate_average(numbers)
        print(f"Average: {avg}")

        # Demonstrate conditional logic
        if avg > 30:
            print("Average is greater than 30")
        else:
            print("Average is 30 or less")

    if __name__ == "__main__":
        main()""")

    # Sample file 2: Random number generation
    f2 = FileInfo(file_name="random.py", file_content="""import random

    def generate_random_numbers():
        # Generate random float between 0 and 1
        random_float = random.random()
        print(f"Random float between 0-1: {random_float}")

        # Generate random integer in specified range
        random_int = random.randint(1, 100)
        print(f"Random integer between 1-100: {random_int}")

        # Generate random float in specified range
        random_range_float = random.uniform(1.5, 5.5)
        print(f"Random float between 1.5-5.5: {random_range_float:.2f}")

        # Randomly select element from list
        numbers = [10, 20, 30, 40, 50]
        random_choice = random.choice(numbers)
        print(f"Random choice from list: {random_choice}")

        # Randomly shuffle list order
        random.shuffle(numbers)
        print(f"Shuffled list: {numbers}")

    if __name__ == "__main__":
        generate_random_numbers()""")

    # Create file list
    l = []
    l.append(f)
    l.append(f2)
    file_list = FilesInfo(files_info=l)

    # Initialize session and agent
    from core.session import Session
    s = Session()

    summary_agent = SummaryAgent(session=s)
    
    # Generate summaries for all files
    result = await summary_agent.batch_summary(file_list)

    print(result)


if __name__ == "__main__":
    asyncio.run(main())


