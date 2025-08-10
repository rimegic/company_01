import os
import logging
from openai import OpenAI
from groq import Groq

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class LLMProcessor:
    """
    Handles interactions with different Large Language Model (LLM) APIs.
    """
    def __init__(self):
        """
        Initializes the API clients for OpenAI and Groq using environment variables.
        """
        self.openai_client = None
        self.groq_client = None

        # Initialize OpenAI client
        openai_api_key = os.getenv("OPENAI_API_KEY")
        if openai_api_key:
            self.openai_client = OpenAI(api_key=openai_api_key)
            logging.info("OpenAI client initialized successfully.")
        else:
            logging.warning("OPENAI_API_KEY not found. OpenAI models will not be available.")

        # Initialize Groq client
        groq_api_key = os.getenv("GROQ_API_KEY")
        if groq_api_key:
            self.groq_client = Groq(api_key=groq_api_key)
            logging.info("Groq client initialized successfully.")
        else:
            logging.warning("GROQ_API_KEY not found. Groq models will not be available.")

        if not self.openai_client and not self.groq_client:
             raise ValueError("No LLM API keys found. Please set OPENAI_API_KEY or GROQ_API_KEY.")

    def generate_response(self, model: str, system_prompt: str, user_message: str) -> str | None:
        """
        Generates a response from the selected LLM.

        :param model: The name of the model to use (e.g., 'gpt-4', 'llama3-8b-8192').
        :param system_prompt: The system prompt to guide the AI's personality.
        :param user_message: The user's message to respond to.
        :return: The generated text response, or None if an error occurs.
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]

        try:
            if "gpt" in model.lower() and self.openai_client:
                logging.info(f"Requesting response from OpenAI model: {model}")
                response = self.openai_client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=0.7,
                )
                return response.choices[0].message.content.strip()

            elif "llama" in model.lower() and self.groq_client:
                logging.info(f"Requesting response from Groq model: {model}")
                response = self.groq_client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=0.7,
                )
                return response.choices[0].message.content.strip()

            else:
                logging.error(f"Model '{model}' is not supported or its client is not initialized.")
                return None

        except Exception as e:
            logging.error(f"An error occurred while calling the {model} API: {e}")
            return None

if __name__ == '__main__':
    # Example usage for testing the module directly
    from dotenv import load_dotenv

    # Load environment variables from a .env file
    load_dotenv()

    try:
        # Instantiate the processor
        llm_processor = LLMProcessor()

        # Define a sample prompt and message
        prompt = "You are a cheerful and helpful AI assistant."
        message = "Hello! Can you tell me a fun fact about space?"

        # Test OpenAI (if key is available)
        if llm_processor.openai_client:
            print("\n--- Testing OpenAI ---")
            # Recommended model, but you can change it
            openai_model = "gpt-4o-mini"
            print(f"Model: {openai_model}")
            response = llm_processor.generate_response(openai_model, prompt, message)
            if response:
                print(f"Response: {response}")
            else:
                print("Failed to get response from OpenAI.")

        # Test Groq (if key is available)
        if llm_processor.groq_client:
            print("\n--- Testing Groq ---")
            # Recommended model, but you can change it
            groq_model = "llama3-8b-8192"
            print(f"Model: {groq_model}")
            response = llm_processor.generate_response(groq_model, prompt, message)
            if response:
                print(f"Response: {response}")
            else:
                print("Failed to get response from Groq.")

    except ValueError as e:
        print(f"Error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
