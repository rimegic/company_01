import gradio as gr
import os
import asyncio
import threading
import time
from dotenv import load_dotenv

# Ensure the src directory is in the path
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from main import LiveAIAvatar

# Load default environment variables
load_dotenv()

# --- Application State ---
# This dictionary will hold the running app instance and its thread
app_state = {
    "app_instance": None,
    "app_thread": None
}

# --- Control Functions ---

def start_avatar(youtube_id, openai_key, groq_key, elevenlabs_key, llm_model, tts_service, tts_voice, ai_name, system_prompt, progress=gr.Progress()):
    """
    Starts the Live AI Avatar application in a separate thread.
    """
    progress(0, desc="Starting...")

    if app_state["app_instance"] and app_state["app_instance"].is_running:
        return "App is already running.", gr.update(interactive=False), gr.update(interactive=True)

    # 1. Set API keys as environment variables for the modules to use
    if openai_key: os.environ["OPENAI_API_KEY"] = openai_key
    if groq_key: os.environ["GROQ_API_KEY"] = groq_key
    if elevenlabs_key: os.environ["ELEVENLABS_API_KEY"] = elevenlabs_key

    progress(0.2, desc="Configuring...")

    # 2. Create config dictionary
    config = {
        "youtube_video_id": youtube_id,
        "llm_model": llm_model,
        "tts_service": tts_service.lower(),
        "tts_voice_id": tts_voice,
        "system_prompt": system_prompt,
        "ai_name": ai_name
    }

    # Basic validation
    if not youtube_id:
        return "YouTube Video ID is required.", gr.update(interactive=True), gr.update(interactive=False)
    if not (openai_key or groq_key):
        return "At least one LLM API Key (OpenAI or Groq) is required.", gr.update(interactive=True), gr.update(interactive=False)

    try:
        # 3. Create and store the app instance
        app = LiveAIAvatar(config)
        app_state["app_instance"] = app
        progress(0.5, desc="Initializing Modules...")

        # 4. Define the target for the new thread
        def run_app():
            try:
                asyncio.run(app.start())
                # Keep thread alive while app is running
                while app.is_running:
                    time.sleep(1)
            except Exception as e:
                print(f"Error running app in thread: {e}") # Log to console

        # 5. Start the app in a new thread
        thread = threading.Thread(target=run_app, daemon=True)
        app_state["app_thread"] = thread
        thread.start()

        progress(1.0, desc="Running!")

        # Give it a moment to ensure it's running
        time.sleep(2)
        if app.is_running:
            return "Status: Running", gr.update(interactive=False), gr.update(interactive=True)
        else:
            return "Status: Error during startup. Check console for logs.", gr.update(interactive=True), gr.update(interactive=False)

    except Exception as e:
        return f"Error: {e}", gr.update(interactive=True), gr.update(interactive=False)


def stop_avatar(progress=gr.Progress()):
    """
    Stops the Live AI Avatar application.
    """
    progress(0, desc="Stopping...")
    app = app_state.get("app_instance")

    if not app or not app.is_running:
        return "Status: Already stopped.", gr.update(interactive=True), gr.update(interactive=False)

    try:
        # The stop method is async, so we need to run it in its event loop
        future = asyncio.run_coroutine_threadsafe(app.stop(), app.main_loop)
        future.result(timeout=10) # Wait for stop to complete

        thread = app_state.get("app_thread")
        if thread:
            thread.join(timeout=5)

        progress(1.0, desc="Stopped")
        status_message = "Status: Stopped"
    except Exception as e:
        status_message = f"Error during shutdown: {e}"

    # Clean up state
    app_state["app_instance"] = None
    app_state["app_thread"] = None

    return status_message, gr.update(interactive=True), gr.update(interactive=False)


# --- Gradio UI Layout ---
with gr.Blocks(theme=gr.themes.Soft()) as demo:
    gr.Markdown("# Live-AI-Avatar Control Panel")
    gr.Markdown("Configure and run your AI VTuber. Make sure VTube Studio is running with the API enabled.")

    with gr.Row():
        start_button = gr.Button("Start Avatar", variant="primary", interactive=True)
        stop_button = gr.Button("Stop Avatar", interactive=False)

    status_label = gr.Label("Status: Stopped")

    with gr.Tab("Configuration"):
        with gr.Row():
            with gr.Column():
                gr.Markdown("### Core Settings")
                youtube_video_id = gr.Textbox(label="YouTube Video ID", placeholder="Enter the ID of a live stream")
                ai_name = gr.Textbox(label="AI Avatar Name", value="AI-Chan", placeholder="Enter the name your AI uses to sign messages")
                system_prompt = gr.TextArea(
                    label="System Prompt",
                    value="You are a cheerful and helpful AI assistant. Keep responses under 30 words.",
                    lines=4,
                    placeholder="Define the AI's personality and instructions."
                )
            with gr.Column():
                gr.Markdown("### API Keys")
                openai_api_key = gr.Textbox(label="OpenAI API Key", type="password", value=os.getenv("OPENAI_API_KEY", ""))
                groq_api_key = gr.Textbox(label="Groq API Key", type="password", value=os.getenv("GROQ_API_KEY", ""))
                elevenlabs_api_key = gr.Textbox(label="ElevenLabs API Key", type="password", value=os.getenv("ELEVENLABS_API_KEY", ""))

        with gr.Row():
            with gr.Column():
                gr.Markdown("### LLM Settings")
                llm_model_select = gr.Dropdown(
                    label="LLM Model",
                    choices=["gpt-4o-mini", "gpt-4-turbo", "llama3-8b-8192", "llama3-70b-8192"],
                    value="gpt-4o-mini"
                )
            with gr.Column():
                gr.Markdown("### TTS Settings")
                tts_service_select = gr.Dropdown(label="TTS Service", choices=["OpenAI", "ElevenLabs"], value="OpenAI")
                tts_voice_id = gr.Textbox(
                    label="TTS Voice ID",
                    value="nova",
                    info="For OpenAI: alloy, echo, etc. For ElevenLabs: Use a valid Voice ID from your account."
                )

    # --- Button Clicks ---
    inputs = [youtube_video_id, openai_api_key, groq_api_key, elevenlabs_api_key, llm_model_select, tts_service_select, tts_voice_id, ai_name, system_prompt]
    outputs = [status_label, start_button, stop_button]

    start_button.click(
        fn=start_avatar,
        inputs=inputs,
        outputs=outputs
    )

    stop_button.click(
        fn=stop_avatar,
        inputs=None,
        outputs=outputs
    )

if __name__ == "__main__":
    demo.launch()
