from abc import ABC, abstractmethod
from typing import Dict, Any
import os
import json
from dotenv import load_dotenv
from pathlib import Path
from groq import Groq

# Load env from config directory
load_dotenv(Path(__file__).parent.parent.parent / "config" / ".env")

class BaseAgent(ABC):
    """Abstract base class for all agents."""
    
    def __init__(self, model: str = "openai/gpt-oss-120b", temperature: float = 0.1):
        """
        Initialize agent with LLM.
        
        Args:
            model: LLM model to use
            temperature: Lower = more deterministic
        """
        self.model = model
        self.temperature = temperature
        
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            print("❌ No GROQ_API_KEY found in environment.")
            
        self.client = Groq(api_key=api_key)
    
    @abstractmethod
    def execute(self, **kwargs) -> Dict[str, Any]:
        """Execute the agent's task. Must be implemented by subclasses."""
        pass
    
    def call_llm(self, prompt: str, response_format: str = "text") -> str:
        """
        Call LLM with prompt.
        
        Args:
            prompt: The prompt to send
            response_format: "text" or "json_object"
        """
        try:
            # Prepare params
            params = {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": self.temperature,
            }
            
            # Groq supports response_format={"type": "json_object"} for some models
            # Only add if specifically requested
            if response_format == "json_object":
                params["response_format"] = {"type": "json_object"}
            
            completion = self.client.chat.completions.create(**params)
            return completion.choices[0].message.content
        except Exception as e:
            print(f"❌ LLM call failed: {e}")
            return None
