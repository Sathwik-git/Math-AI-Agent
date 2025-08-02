from langchain_core.language_models import BaseLanguageModel  # or use your Gemini wrapper
from typing import Dict
import re
import logging
logger = logging.getLogger(__name__)

class GuardrailsManager:
    def __init__(self, llm: BaseLanguageModel):
        self.llm = llm

        self.profanity_pattern = re.compile(
            r'\b(fuck|shit|bitch|asshole|bastard|damn|crap|dick|piss|cunt|slut)\b', re.IGNORECASE
        )
        self.off_topic_pattern = re.compile(
            r'\b(politics?|religion|relationship|game|celebrity|movie|AI|LLM|language model|OpenAI|sex|drugs|violence|hack|python|java|code|bash|terminal|linux|github)\b',
            re.IGNORECASE
        )
        self.trolling_pattern = re.compile(r'(stupid question|kill myself|hate math|you are dumb)', re.IGNORECASE)
        self.code_pattern = re.compile(r'```(?:python|bash|html)?[\s\S]*?```')
        self.url_pattern = re.compile(r'https?://[^\s]+')

    def _llm_check_math_question(self, question: str) -> bool:
        prompt = f"""
        Return either yes or no based on what do you think this {question} related to math. Only return a single word either 'yes' or 'no'. Do not return anything extra
"""

        try:
            logger.info(f"[LLM] Invoking LLM with prompt:\n{prompt}")
            response = self.llm.invoke(prompt)
            logger.info(f"[LLM Classification] Q: {question}\n → Response: {response}")
            result = response.content
            logger.info(f"[LLM Classification] Q: {question}\n → Cleaned Response: {result}")
            return result
        except Exception as e:
            logger.error(f"[LLM ERROR] Failed to invoke LLM for classification: {e}")
            return False

    def validate_input(self, question: str) -> Dict:
        question = question.strip()

        if self.profanity_pattern.search(question):
            return {
                "valid": False,
                "error": "Inappropriate language is not allowed. This is an educational platform."
            }

        if self.trolling_pattern.search(question):
            return {
                "valid": False,
                "error": "Please maintain a respectful tone. We're here to help with math."
            }

        if self.off_topic_pattern.search(question):
            return {
                "valid": False,
                "error": "This platform is for mathematics-related education only."
            }

        if self.code_pattern.search(question) or self.url_pattern.search(question):
            return {
                "valid": False,
                "error": "Please do not include code or links. Focus on math questions."
            }

       
        is_math = self._llm_check_math_question(question)
        if not is_math:
            return {
                "valid": False,
                "error": "Your question must be math-related. Try rephrasing it with numbers or operations."
            }

        return {
            "valid": True,
            "processed_input": question
        }

    def validate_output(self, response: str) -> Dict:
        response = response.strip()

        if "as an ai" in response.lower() or "I don't know" in response.lower():
            return {
                "valid": False,
                "error": "The response might be unclear or incomplete. Please try again."
            }

        response = re.sub(r"As an AI.*?\.", "", response, flags=re.IGNORECASE)
        response = re.sub(r"I'm just a language model.*?\.", "", response, flags=re.IGNORECASE)
        response = re.sub(r"This might not be accurate.*?\.", "", response, flags=re.IGNORECASE)

        if not re.search(r'(Step\s*\d+|1\.)', response):
            response = "Step 1: " + response

        if "final answer" not in response.lower():
            response += "\n\nFinal Answer: [Please verify your final result]"

        return {
            "valid": True,
            "processed_response": response
        }
