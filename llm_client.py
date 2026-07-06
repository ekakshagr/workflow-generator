import logging
from openai import OpenAI
import config

logger = logging.getLogger("pipeline.llm_client")

class LLMClient:
    """
    Reusable LLM client wrapper configured for Groq API via the OpenAI SDK.
    Supports classmethod generation using environment configurations.
    """
    _instance = None

    @classmethod
    def _get_client_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self.api_key = config.GROQ_API_KEY
        self.base_url = config.GROQ_API_BASE_URL
        self.model_name = config.MODEL_NAME

        # Groq API endpoint setup
        self.client = OpenAI(
            api_key=self.api_key or "mocked_key",
            base_url=self.base_url
        )

    def _generate(self, prompt: str) -> str:
        logger.info(f"Sending LLM request to {self.base_url} with model: {self.model_name}")
        
        if not self.api_key:
            logger.warning("GROQ_API_KEY is not set. The LLM request may fail unless API calls are mocked.")

        try:
            # Groq API call configuration: temperature=0, stream=False, max_tokens=4096
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.0,
                max_tokens=4096,
                stream=False
            )
            content = response.choices[0].message.content
            if content is None:
                raise config.APIError("LLM response content was empty.")
            
            logger.info("LLM request completed successfully.")
            return content

        except Exception as e:
            logger.error(f"LLM request failed: {e}")
            err_str = str(e).lower()
            
            # Map common API error categories to our custom exceptions
            if "timeout" in err_str:
                raise config.APITimeoutError(f"API request timed out: {e}")
            elif "rate limit" in err_str or "429" in err_str:
                raise config.APIRateLimitError(f"API rate limit exceeded: {e}")
            else:
                raise config.APIError(f"API call encountered an error: {e}")

    @classmethod
    def generate(cls, prompt: str) -> str:
        """
        Extract workflow JSON or text using LLMClient.generate(prompt).
        """
        return cls._get_client_instance()._generate(prompt)
