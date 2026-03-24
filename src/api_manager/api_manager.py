import os
import time
import json
from collections import defaultdict
import logging
from typing import Literal, Dict, Any, Optional
import requests

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RateLimiter:
    """Tracks request counts per minute for API keys and determines if a key is rate-limited."""
    def __init__(self, limits_per_minute: Dict[str, int]):
        self.limits_per_minute = limits_per_minute  # e.g., {'gemini_key_1': 60, 'gemini_key_2': 60}
        self.request_timestamps = defaultdict(list) # Stores timestamps of requests for each key

    def record_request(self, key_name: str):
        """Records a request for a given key."""
        current_time = time.time()
        self.request_timestamps[key_name].append(current_time)

    def _clean_old_requests(self, key_name: str):
        """Removes requests older than 60 seconds."""
        current_time = time.time()
        self.request_timestamps[key_name] = [
            ts for ts in self.request_timestamps[key_name] if current_time - ts < 60
        ]

    def is_rate_limited(self, key_name: str, buffer: int = 5) -> bool:
        """Checks if a key is nearing its rate limit, with an optional buffer."""
        self._clean_old_requests(key_name)
        current_count = len(self.request_timestamps[key_name])
        limit = self.limits_per_minute.get(key_name, 0) # Default to 0 if no limit defined

        # Proactively switch before hitting the hard limit (80% of limit)
        return current_count >= (limit * 0.8)

class APIManager:
    """Routes API requests to different LLM models based on task type and rate limits."""
    def __init__(self):
        # API Keys provided by the user
        self.gemini_flash_key_1 = "AIzaSyBelelR7W9NlgiRqK9Ph93P9-VsNeGY70I"
        self.gemini_flash_key_2 = "AIzaSyDxy529OEKcHNK-e7YDW66fWf04LhrTbks"
        self.ollama_endpoint = "http://localhost:11434/api/generate"

        # Define rate limits (example values, should be based on actual API limits)
        # Assuming Gemini 2.0 Flash has a rate limit of 60 requests per minute
        self.limits_per_minute = {
            "gemini_flash_key_1": 60,
            "gemini_flash_key_2": 60
        }
        self.rate_limiter = RateLimiter(limits_per_minute=self.limits_per_minute)

        self.active_gemini_key_name = "gemini_flash_key_1"
        self.gemini_key_map = {
            "gemini_flash_key_1": self.gemini_flash_key_1,
            "gemini_flash_key_2": self.gemini_flash_key_2,
        }
        logger.info(f"Initialized API Manager. Active Gemini key: {self.active_gemini_key_name}")

    def _switch_gemini_key(self, reason: str):
        """Switches the active Gemini key."""
        if self.active_gemini_key_name == "gemini_flash_key_1":
            self.active_gemini_key_name = "gemini_flash_key_2"
        else:
            self.active_gemini_key_name = "gemini_flash_key_1"
        logger.info(f"Model switch: Switched to {self.active_gemini_key_name} - Reason: {reason}")

    def _get_gemini_key(self) -> str:
        """Returns the current active Gemini key, switching if necessary."""
        # Check if the active key is nearing its limit (80% threshold)
        if self.rate_limiter.is_rate_limited(self.active_gemini_key_name):
            # Check if the OTHER key is also rate-limited
            other_key_name = "gemini_flash_key_2" if self.active_gemini_key_name == "gemini_flash_key_1" else "gemini_flash_key_1"
            if self.rate_limiter.is_rate_limited(other_key_name):
                logger.warning(f"Both Gemini keys ({self.active_gemini_key_name} and {other_key_name}) are nearing rate limits. Proceeding with {self.active_gemini_key_name}.")
                # In a real scenario, you might want to implement a retry mechanism with backoff here.
                pass
            else:
                self._switch_gemini_key("Proactive rate limit avoidance (approaching 80%)")
        return self.gemini_key_map[self.active_gemini_key_name]

    def _is_simple_task(self, task_description: str) -> bool:
        """Heuristic to determine if a task is simple based on token length."""
        # A simple heuristic: consider tasks with less than 100 words as simple
        return len(task_description.split()) < 100

    def query_model(
        self,
        task_description: str,
        long_context_flag: bool = False,
        **kwargs: Any
    ) -> Dict[str, Any]:
        """
        Routes an API request to the appropriate model.

        Args:
            task_description: The text description of the task for the LLM.
            long_context_flag: If True, forces routing to Gemini (complex task).
            **kwargs: Additional parameters for the LLM API call.

        Returns:
            A dictionary containing the model response (conceptual).
        """
        if self._is_simple_task(task_description) and not long_context_flag:
            logger.info(f"Routing 'simple' task to Ollama (qwen3:8b).")
            # Conceptual call to Ollama. In a real implementation, you'd use a requests library here.
            # self.rate_limiter.record_request("ollama") # If Ollama had a rate limit
            try:
                ollama_response = requests.post(
                    self.ollama_endpoint,
                    json={"model": "qwen3:8b", "prompt": task_description}
                )
                ollama_response.raise_for_status() # Raise HTTPError for bad responses (4xx or 5xx)
                ollama_response_text = ollama_response.text
                logger.info(f"Raw Ollama response: {ollama_response_text[:500]}") # Log first 500 chars of raw response

                generated_content = ""
                for line in ollama_response_text.strip().split('\n'):
                    try:
                        json_obj = json.loads(line)
                        generated_content += json_obj.get('response', '')
                    except json.JSONDecodeError:
                        logger.warning(f"Could not decode JSON from line: {line}")

                if not generated_content:
                    # Fallback to raw text if no 'response' fields were found
                    generated_content = ollama_response_text
                return {
                    "model": "ollama qwen3:8b",
                    "response": generated_content,
                    "api_key_used": "N/A (local/free)",
                }
            except requests.exceptions.RequestException as e:
                logger.error(f"Error calling Ollama: {e}")
                return {
                    "model": "ollama qwen3:8b",
                    "error": str(e),
                    "api_key_used": "N/A (local/free)",
                }
        else:
            current_gemini_key_name = self.active_gemini_key_name
            gemini_api_key = self._get_gemini_key() # Get potentially switched key
            self.rate_limiter.record_request(current_gemini_key_name) # Record request for the key that was *active when the request was made*

            logger.info(f"Routing 'complex/longContext' task to Gemini 2.0 Flash using masked key.")
            # Conceptual call to Gemini API. In a real implementation, you'd use a Google AI SDK here.
            try:
                gemini_response = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent?key={gemini_api_key}",
                    data=json.dumps({"contents": [{"parts": [{"text": task_description}]}]}),
                    headers={'Content-Type': 'application/json'}
                )
                gemini_response.raise_for_status() # Raise HTTPError for bad responses (4xx or 5xx)
                gemini_response_json = gemini_response.json()
                # Extract the text content from Gemini's response structure
                generated_content = ""
                candidates = gemini_response_json.get('candidates', [])
                if candidates:
                    parts = candidates[0].get('content', {}).get('parts', [])
                    if parts:
                        generated_content = parts[0].get('text', '')
                return {
                    "model": "Gemini 2.0 Flash",
                    "response": generated_content,
                    "api_key_used": "masked", # Mask API key in output
                }
            except requests.exceptions.RequestException as e:
                logger.error(f"Error calling Gemini Flash: {e}")
                return {
                    "model": "Gemini 2.0 Flash",
                    "error": str(e),
                    "api_key_used": current_gemini_key_name,
                }

# Example usage (conceptual, not part of the file itself):
# manager = APIManager()
# simple_response = manager.query_model(task_description="Tell me a joke")
# complex_response = manager.query_model(task_description="Write a Python function for a binary search tree.", long_context_flag=True)