import os
import queue
import threading
import asyncio
import logging
from dotenv import load_dotenv

from youtube_chat_listener import YouTubeChatListener
from llm_processor import LLMProcessor
from tts_generator import TextToSpeechGenerator
from vtube_studio_controller import VTubeStudioController

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

class LiveAIAvatar:
    """
    The main application class that orchestrates all modules.
    """
    def __init__(self, config: dict):
        self.config = config
        self.message_queue = queue.Queue()
        self.is_running = False
        self.processing_thread = None
        self.listener_thread = None
        self.main_loop = None

        # Initialize modules
        self.youtube_listener = YouTubeChatListener(
            video_id=config["youtube_video_id"],
            message_queue=self.message_queue
        )
        self.llm_processor = LLMProcessor()
        self.tts_generator = TextToSpeechGenerator()
        self.vts_controller = VTubeStudioController()

    def _processing_loop(self):
        """The main loop for processing messages from the queue."""
        while self.is_running:
            try:
                # Wait for a message; timeout to allow checking is_running flag
                message = self.message_queue.get(timeout=1)

                # Prevent replying to self
                author = message.split(":")[0]
                if author.lower() == self.config["ai_name"].lower():
                    logging.info(f"Ignoring message from self: {message}")
                    continue

                logging.info(f"Processing message: {message}")

                # 1. Get LLM response
                text_response = self.llm_processor.generate_response(
                    model=self.config["llm_model"],
                    system_prompt=self.config["system_prompt"],
                    user_message=message
                )
                if not text_response:
                    logging.warning("No response from LLM.")
                    continue

                logging.info(f"LLM Response: {text_response}")

                # Add AI's own message to the queue to prevent self-reply loops if chat is fast
                # This is a simple way to make the AI aware of its own last message.
                self.message_queue.put(f"{self.config['ai_name']}: {text_response}")

                # 2. Convert response to speech
                audio_file_path = self.tts_generator.generate_audio(
                    text=text_response,
                    service=self.config["tts_service"],
                    voice_id=self.config["tts_voice_id"]
                )
                if not audio_file_path:
                    logging.error("Failed to generate audio file.")
                    continue

                # 3. Trigger VTube Studio avatar
                # We need to run the async speak method in the main event loop
                if self.main_loop and self.main_loop.is_running():
                    future = asyncio.run_coroutine_threadsafe(
                        self.vts_controller.speak(audio_file_path),
                        self.main_loop
                    )
                    future.result() # Wait for the async function to complete

                # 4. Clean up the audio file
                try:
                    os.remove(audio_file_path)
                    logging.info(f"Removed temporary audio file: {audio_file_path}")
                except OSError as e:
                    logging.error(f"Error removing audio file {audio_file_path}: {e}")

            except queue.Empty:
                continue # No message, just loop again
            except Exception as e:
                logging.error(f"An error occurred in the processing loop: {e}")

    async def start(self):
        """Starts the AI Avatar application."""
        if self.is_running:
            logging.warning("Application is already running.")
            return

        logging.info("Starting Live AI Avatar...")
        self.is_running = True
        self.main_loop = asyncio.get_running_loop()

        # Connect to VTube Studio
        is_connected = await self.vts_controller.connect()
        if not is_connected:
            logging.error("Could not connect to VTube Studio. Aborting start.")
            self.is_running = False
            return

        # Start the YouTube listener in a separate thread
        self.listener_thread = threading.Thread(target=self.youtube_listener.start_listening, daemon=True)
        self.listener_thread.start()
        logging.info("YouTube listener started.")

        # Start the message processing loop in a separate thread
        self.processing_thread = threading.Thread(target=self._processing_loop, daemon=True)
        self.processing_thread.start()
        logging.info("Message processing loop started.")
        print("AI Avatar is now running. Press Ctrl+C in the console to stop.")

    async def stop(self):
        """Stops the AI Avatar application."""
        if not self.is_running:
            logging.warning("Application is not running.")
            return

        logging.info("Stopping Live AI Avatar...")
        self.is_running = False

        # Stop the listener
        self.youtube_listener.stop_listening()
        if self.listener_thread:
            self.listener_thread.join(timeout=2)

        # Stop the processing thread
        # The thread will exit on its own as is_running is False
        if self.processing_thread:
            self.processing_thread.join(timeout=2)

        # Disconnect from VTube Studio
        await self.vts_controller.disconnect()

        # Clear the queue
        while not self.message_queue.empty():
            self.message_queue.get_nowait()

        logging.info("Live AI Avatar has been stopped.")


async def main():
    """Main function to run the application."""
    load_dotenv()

    # Configuration will be loaded from the UI in the final app
    # For now, we use a default config.
    config = {
        "youtube_video_id": os.getenv("YOUTUBE_VIDEO_ID"),
        "llm_model": "gpt-4o-mini", # or "llama3-8b-8192"
        "tts_service": "openai", # or "elevenlabs"
        "tts_voice_id": "nova", # For ElevenLabs, use a specific voice ID
        "system_prompt": "You are a friendly and slightly mischievous AI VTuber. Keep your responses short and engaging.",
        "ai_name": "JulesBot" # The name of your AI, to prevent self-reply
    }

    if not config["youtube_video_id"]:
        print("Error: YOUTUBE_VIDEO_ID not found in .env file. Please set it.")
        return

    app = LiveAIAvatar(config)

    try:
        await app.start()
        # Keep the main function alive
        while app.is_running:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\nShutdown signal received.")
    except Exception as e:
        logging.error(f"An unexpected error in main: {e}")
    finally:
        if app.is_running:
            await app.stop()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Application terminated by user.")
