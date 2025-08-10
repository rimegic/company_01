import asyncio
import os
import logging
import pygame
import pyvts

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class VTubeStudioController:
    """
    Controls VTube Studio actions like playing audio and triggering lip-sync.
    """
    def __init__(self, port: int = None):
        """
        Initializes the VTube Studio controller and pygame mixer.
        """
        self.port = port if port else int(os.getenv("VTS_PORT", 8001))
        self.vts = None
        self.plugin_info = {
            "plugin_name": "LiveAIAvatar",
            "developer": "Jules",
            "authentication_token_path": "./token.txt"
        }

        # Initialize pygame mixer
        try:
            pygame.mixer.init()
            logging.info("Pygame mixer initialized successfully.")
        except Exception as e:
            logging.error(f"Failed to initialize pygame mixer: {e}")
            raise

    async def connect(self) -> bool:
        """
        Connects to the VTube Studio API.
        :return: True if connection is successful, False otherwise.
        """
        if self.vts and self.vts.ws.is_alive:
            logging.info("Already connected to VTube Studio.")
            return True

        self.vts = pyvts.vts(plugin_info=self.plugin_info, port=self.port)
        try:
            await self.vts.connect()
            await self.vts.request_authenticate()
            logging.info("Successfully connected and authenticated with VTube Studio.")
            return True
        except Exception as e:
            logging.error(f"Failed to connect to VTube Studio: {e}")
            self.vts = None
            return False

    async def disconnect(self):
        """
        Disconnects from the VTube Studio API.
        """
        if self.vts and self.vts.ws.is_alive:
            await self.vts.close()
            logging.info("Disconnected from VTube Studio.")
            self.vts = None

    async def speak(self, audio_file_path: str, hotkey_id: str = "Trigger-Microphone"):
        """
        Plays an audio file and triggers a hotkey in VTube Studio for lip-sync.

        This method assumes the user has set up:
        1. A virtual audio cable to route this script's audio output to VTS's microphone input.
        2. A hotkey in VTube Studio with the specified `hotkey_id` that toggles the
           "Use Microphone for Lip Sync" setting.

        :param audio_file_path: Path to the .mp3 audio file.
        :param hotkey_id: The ID of the hotkey to trigger in VTube Studio.
        """
        if not self.vts or not await self.vts.is_connected():
            logging.error("Not connected to VTube Studio. Cannot perform action.")
            return

        if not os.path.exists(audio_file_path):
            logging.error(f"Audio file not found: {audio_file_path}")
            return

        try:
            # 1. Trigger hotkey to enable microphone lip-sync in VTS
            logging.info(f"Triggering hotkey '{hotkey_id}' to start lip-sync.")
            trigger_request = self.vts.vts_request.requestTriggerHotkey(hotkey_id)
            await self.vts.request(trigger_request)

            # 2. Play the audio file
            logging.info(f"Playing audio file: {audio_file_path}")
            pygame.mixer.music.load(audio_file_path)
            pygame.mixer.music.play()

            # 3. Wait for the audio to finish playing without blocking the event loop
            while pygame.mixer.music.get_busy():
                await asyncio.sleep(0.1)
            logging.info("Audio playback finished.")

            # 4. Trigger the hotkey again to disable microphone lip-sync
            # This makes the avatar's mouth stop moving after speech.
            logging.info(f"Triggering hotkey '{hotkey_id}' to stop lip-sync.")
            await self.vts.request(trigger_request)

        except Exception as e:
            logging.error(f"An error occurred during speak action: {e}")


if __name__ == '__main__':
    # Example usage for testing the module directly
    async def main():
        from dotenv import load_dotenv
        load_dotenv()

        # Create a dummy audio file for testing purposes
        temp_dir = "temp_audio"
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)
        dummy_audio_file = os.path.join(temp_dir, "test_audio.mp3")

        # This is a bit of a hack: create a silent mp3 using ffmpeg if available,
        # or just create an empty file. For real testing, use a real mp3.
        if not os.path.exists(dummy_audio_file):
            print(f"Creating a dummy empty file for testing: {dummy_audio_file}")
            open(dummy_audio_file, 'a').close()
            print("NOTE: For a real test, replace this with an actual .mp3 file.")

        controller = None
        try:
            print("Attempting to connect to VTube Studio...")
            print("Please ensure VTube Studio is running and the API is enabled.")
            controller = VTubeStudioController()
            is_connected = await controller.connect()

            if is_connected:
                print("\nConnection successful.")
                print("Testing the 'speak' function in 3 seconds...")
                await asyncio.sleep(3)
                # In a real scenario, this hotkey ID should match one in VTube Studio
                await controller.speak(dummy_audio_file, hotkey_id="Trigger-Microphone")
                print("\n'speak' function test complete.")
            else:
                print("\nConnection failed. Please check VTube Studio settings.")

        except Exception as e:
            print(f"\nAn error occurred in the main test block: {e}")
        finally:
            if controller:
                await controller.disconnect()
                print("\nDisconnected.")

    # Run the async main function
    if __name__ == '__main__':
        try:
            asyncio.run(main())
        except KeyboardInterrupt:
            print("\nProgram interrupted by user.")
