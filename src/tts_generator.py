import os
import logging
from openai import OpenAI
from elevenlabs.client import ElevenLabs
from elevenlabs import save as save_elevenlabs_audio
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class TextToSpeechGenerator:
    """
    Generates audio from text using different Text-to-Speech (TTS) services.
    """
    def __init__(self, temp_audio_dir: str = "temp_audio"):
        """
        Initializes API clients and sets up a directory for temporary audio files.
        """
        self.openai_client = None
        self.elevenlabs_client = None

        # Initialize OpenAI client
        openai_api_key = os.getenv("OPENAI_API_KEY")
        if openai_api_key:
            self.openai_client = OpenAI(api_key=openai_api_key)
            logging.info("OpenAI client for TTS initialized successfully.")
        else:
            logging.warning("OPENAI_API_KEY not found. OpenAI TTS will not be available.")

        # Initialize ElevenLabs client
        elevenlabs_api_key = os.getenv("ELEVENLABS_API_KEY")
        if elevenlabs_api_key:
            self.elevenlabs_client = ElevenLabs(api_key=elevenlabs_api_key)
            logging.info("ElevenLabs client initialized successfully.")
        else:
            logging.warning("ELEVENLABS_API_KEY not found. ElevenLabs TTS will not be available.")

        # Create directory for temporary audio files
        self.temp_audio_dir = temp_audio_dir
        if not os.path.exists(self.temp_audio_dir):
            os.makedirs(self.temp_audio_dir)
            logging.info(f"Created temporary audio directory: {self.temp_audio_dir}")

    def generate_audio(self, text: str, service: str, voice_id: str = "alloy") -> str | None:
        """
        Generates an audio file from text using the specified service.

        :param text: The text to convert to speech.
        :param service: The TTS service to use ('openai' or 'elevenlabs').
        :param voice_id: The voice to use. For OpenAI: 'alloy', 'echo', 'fable', 'onyx', 'nova', 'shimmer'.
                         For ElevenLabs: a specific voice ID from your account.
        :return: The file path of the generated .mp3 file, or None if an error occurs.
        """
        output_filename = os.path.join(self.temp_audio_dir, f"tts_{uuid.uuid4()}.mp3")

        try:
            if service.lower() == 'openai' and self.openai_client:
                logging.info(f"Generating audio with OpenAI TTS using voice '{voice_id}'...")
                response = self.openai_client.audio.speech.create(
                    model="tts-1",
                    voice=voice_id,
                    input=text
                )
                response.stream_to_file(output_filename)
                logging.info(f"Audio file saved to {output_filename}")
                return output_filename

            elif service.lower() == 'elevenlabs' and self.elevenlabs_client:
                if not voice_id:
                    logging.error("Voice ID is required for ElevenLabs.")
                    return None
                logging.info(f"Generating audio with ElevenLabs using voice ID '{voice_id}'...")
                audio = self.elevenlabs_client.generate(text=text, voice=voice_id)
                save_elevenlabs_audio(audio, output_filename)
                logging.info(f"Audio file saved to {output_filename}")
                return output_filename

            else:
                logging.error(f"TTS service '{service}' is not supported or its client is not initialized.")
                return None

        except Exception as e:
            logging.error(f"An error occurred during TTS generation with {service}: {e}")
            return None

if __name__ == '__main__':
    # Example usage for testing the module directly
    from dotenv import load_dotenv

    load_dotenv()

    try:
        tts_generator = TextToSpeechGenerator()
        text_to_speak = "Hello, world! This is a test of the text-to-speech generation."

        # Test OpenAI TTS
        if tts_generator.openai_client:
            print("\n--- Testing OpenAI TTS ---")
            openai_audio_path = tts_generator.generate_audio(text_to_speak, service='openai', voice_id='nova')
            if openai_audio_path:
                print(f"OpenAI audio generated successfully: {openai_audio_path}")
            else:
                print("Failed to generate audio with OpenAI.")

        # Test ElevenLabs TTS
        if tts_generator.elevenlabs_client:
            print("\n--- Testing ElevenLabs TTS ---")
            # IMPORTANT: Replace with a valid Voice ID from your ElevenLabs account
            elevenlabs_voice_id = "Rachel" # A common default, but might not be on all accounts
            print(f"Using ElevenLabs Voice ID: {elevenlabs_voice_id}")
            elevenlabs_audio_path = tts_generator.generate_audio(text_to_speak, service='elevenlabs', voice_id=elevenlabs_voice_id)
            if elevenlabs_audio_path:
                print(f"ElevenLabs audio generated successfully: {elevenlabs_audio_path}")
            else:
                print("Failed to generate audio with ElevenLabs. Check your Voice ID.")

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
