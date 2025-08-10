import pytchat
import queue
import logging
import time

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class YouTubeChatListener:
    """
    Connects to a YouTube live stream and fetches chat messages.
    """
    def __init__(self, video_id: str, message_queue: queue.Queue):
        """
        Initializes the chat listener.

        :param video_id: The ID of the YouTube live stream video.
        :param message_queue: A thread-safe queue to put messages into.
        """
        if not video_id:
            raise ValueError("YouTube Video ID is required.")

        self.video_id = video_id
        self.message_queue = message_queue
        self.chat = None
        self._is_running = False

    def start_listening(self):
        """
        Starts listening to the YouTube chat in a loop.
        """
        try:
            self.chat = pytchat.create(video_id=self.video_id)
            self._is_running = True
            logging.info(f"Successfully connected to YouTube chat for video ID: {self.video_id}")
        except Exception as e:
            logging.error(f"Failed to create pytchat instance: {e}")
            self._is_running = False
            return

        while self._is_running and self.chat.is_alive():
            try:
                for c in self.chat.get().sync_items():
                    message = f"{c.author.name}: {c.message}"
                    logging.info(f"New message received: {message}")
                    self.message_queue.put(message)
            except Exception as e:
                logging.error(f"An error occurred while fetching chat messages: {e}")
                # To prevent rapid-fire error logging, wait a bit before retrying
                time.sleep(5)

        logging.info("YouTube chat listener has stopped.")

    def stop_listening(self):
        """
        Stops the listener and terminates the chat connection.
        """
        logging.info("Stopping YouTube chat listener...")
        self._is_running = False
        if self.chat:
            self.chat.terminate()

if __name__ == '__main__':
    # Example usage for testing the module directly
    import os
    from dotenv import load_dotenv
    import threading

    load_dotenv()

    YOUTUBE_VIDEO_ID = os.getenv("YOUTUBE_VIDEO_ID")

    if not YOUTUBE_VIDEO_ID:
        print("Error: YOUTUBE_VIDEO_ID not found in .env file.")
        print("Please create a .env file and add the variable.")
        print("For testing, you can find a live stream on YouTube and use its video ID.")
    else:
        print(f"Attempting to connect to YouTube video ID: {YOUTUBE_VIDEO_ID}")

        # Create a queue to hold the messages
        chat_queue = queue.Queue()

        # Create a listener instance
        listener = YouTubeChatListener(video_id=YOUTUBE_VIDEO_ID, message_queue=chat_queue)

        # Start listening in a separate thread
        listener_thread = threading.Thread(target=listener.start_listening, daemon=True)
        listener_thread.start()

        print("Listener started. Press Ctrl+C to stop.")

        try:
            # Main thread can do other things, here we just print messages from the queue
            while True:
                try:
                    message = chat_queue.get(timeout=1) # Wait for 1 second
                    print(f"Message from queue: {message}")
                except queue.Empty:
                    continue
        except KeyboardInterrupt:
            print("\nShutting down...")
            listener.stop_listening()
            listener_thread.join()
            print("Shutdown complete.")
