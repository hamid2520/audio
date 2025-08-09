"""
Real-Time AI Voice Chat Backend
FastAPI server with WebSocket support for voice chat
"""
import asyncio
import json
import logging
from typing import Dict, Any
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager

from config import settings
from modules.audio_module import AudioProcessor
from modules.llm_module import LLMProcessor
from modules.turndetect import TurnDetector
from modules.connection_manager import ConnectionManager

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global managers
connection_manager = ConnectionManager()
audio_processor = None
llm_processor = None
turn_detector = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global audio_processor, llm_processor, turn_detector
    
    # Startup
    logger.info("Starting Voice Chat AI Backend...")
    
    # Initialize processors
    audio_processor = AudioProcessor(settings)
    llm_processor = LLMProcessor(settings)
    turn_detector = TurnDetector(settings)
    
    # Initialize processors
    await audio_processor.initialize()
    await llm_processor.initialize()
    
    logger.info("All processors initialized successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Voice Chat AI Backend...")
    if audio_processor:
        await audio_processor.cleanup()
    if llm_processor:
        await llm_processor.cleanup()

# Create FastAPI app
app = FastAPI(
    title="Voice Chat AI Backend",
    description="Real-time AI voice chat with streaming audio and WebSocket communication",
    version="1.0.0",
    lifespan=lifespan
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def get_index():
    """Serve the main HTML page"""
    try:
        with open("static/index.html", "r") as f:
            content = f.read()
        return HTMLResponse(content=content)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Frontend not found")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "processors": {
            "audio": audio_processor is not None,
            "llm": llm_processor is not None,
            "turn_detector": turn_detector is not None
        }
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Main WebSocket endpoint for voice chat"""
    await connection_manager.connect(websocket)
    client_id = id(websocket)
    
    logger.info(f"Client {client_id} connected")
    
    try:
        # Initialize client session
        session_data = {
            "audio_buffer": bytearray(),
            "is_speaking": False,
            "conversation_history": [],
            "partial_transcript": "",
            "ai_speaking": False
        }
        
        await websocket.send_json({
            "type": "connection",
            "status": "connected",
            "client_id": str(client_id)
        })
        
        while True:
            # Receive message from client
            message = await websocket.receive()
            
            if message["type"] == "websocket.receive":
                if "bytes" in message:
                    # Handle audio data
                    await handle_audio_data(websocket, message["bytes"], session_data)
                elif "text" in message:
                    # Handle text commands
                    data = json.loads(message["text"])
                    await handle_text_command(websocket, data, session_data)
                    
    except WebSocketDisconnect:
        logger.info(f"Client {client_id} disconnected")
    except Exception as e:
        logger.error(f"Error in websocket connection {client_id}: {str(e)}")
    finally:
        connection_manager.disconnect(websocket)

async def handle_audio_data(websocket: WebSocket, audio_data: bytes, session_data: Dict[str, Any]):
    """Handle incoming audio data from client"""
    try:
        # Add audio data to buffer
        session_data["audio_buffer"].extend(audio_data)
        
        # Check if we have enough data to process
        if len(session_data["audio_buffer"]) >= settings.chunk_size * 2:  # 2 chunks minimum
            
            # Detect if user is speaking
            is_speaking = turn_detector.detect_speech(bytes(session_data["audio_buffer"]))
            
            if is_speaking and not session_data["is_speaking"]:
                # User started speaking
                session_data["is_speaking"] = True
                await websocket.send_json({
                    "type": "speech_start",
                    "message": "Listening..."
                })
                
                # Stop AI if it's currently speaking
                if session_data["ai_speaking"]:
                    await audio_processor.stop_playback()
                    session_data["ai_speaking"] = False
                    await websocket.send_json({
                        "type": "ai_interrupted",
                        "message": "AI interrupted"
                    })
            
            elif not is_speaking and session_data["is_speaking"]:
                # User stopped speaking - process the audio
                session_data["is_speaking"] = False
                await process_complete_utterance(websocket, session_data)
            
            # Process partial transcription while speaking
            if is_speaking and len(session_data["audio_buffer"]) > settings.chunk_size * 4:
                partial_text = await audio_processor.transcribe_partial(bytes(session_data["audio_buffer"]))
                if partial_text and partial_text != session_data["partial_transcript"]:
                    session_data["partial_transcript"] = partial_text
                    await websocket.send_json({
                        "type": "partial_transcript",
                        "text": partial_text
                    })
            
            # Keep only recent audio data
            if len(session_data["audio_buffer"]) > settings.chunk_size * 10:
                session_data["audio_buffer"] = session_data["audio_buffer"][-settings.chunk_size * 8:]
                
    except Exception as e:
        logger.error(f"Error handling audio data: {str(e)}")
        await websocket.send_json({
            "type": "error",
            "message": f"Audio processing error: {str(e)}"
        })

async def process_complete_utterance(websocket: WebSocket, session_data: Dict[str, Any]):
    """Process complete user utterance"""
    try:
        if not session_data["audio_buffer"]:
            return
            
        # Transcribe the complete audio
        transcript = await audio_processor.transcribe_complete(bytes(session_data["audio_buffer"]))
        
        if not transcript or transcript.strip() == "":
            await websocket.send_json({
                "type": "transcript",
                "text": "",
                "message": "No speech detected"
            })
            session_data["audio_buffer"].clear()
            return
        
        # Send final transcript
        await websocket.send_json({
            "type": "transcript",
            "text": transcript
        })
        
        # Add to conversation history
        session_data["conversation_history"].append({
            "role": "user",
            "content": transcript
        })
        
        # Generate AI response
        await websocket.send_json({
            "type": "ai_thinking",
            "message": "AI is thinking..."
        })
        
        # Get LLM response
        ai_response = await llm_processor.generate_response(
            transcript, 
            session_data["conversation_history"]
        )
        
        if ai_response:
            # Add AI response to history
            session_data["conversation_history"].append({
                "role": "assistant", 
                "content": ai_response
            })
            
            # Send text response
            await websocket.send_json({
                "type": "ai_response",
                "text": ai_response
            })
            
            # Generate and stream audio response
            session_data["ai_speaking"] = True
            await websocket.send_json({
                "type": "ai_speaking_start",
                "message": "AI is speaking..."
            })
            
            async for audio_chunk in audio_processor.text_to_speech_stream(ai_response):
                if not session_data["ai_speaking"]:  # Check if interrupted
                    break
                await websocket.send_bytes(audio_chunk)
            
            session_data["ai_speaking"] = False
            await websocket.send_json({
                "type": "ai_speaking_end",
                "message": "AI finished speaking"
            })
        
        # Clear audio buffer
        session_data["audio_buffer"].clear()
        session_data["partial_transcript"] = ""
        
    except Exception as e:
        logger.error(f"Error processing utterance: {str(e)}")
        await websocket.send_json({
            "type": "error",
            "message": f"Processing error: {str(e)}"
        })

async def handle_text_command(websocket: WebSocket, data: Dict[str, Any], session_data: Dict[str, Any]):
    """Handle text-based commands from client"""
    try:
        command = data.get("command")
        
        if command == "interrupt":
            # Interrupt AI speaking
            if session_data["ai_speaking"]:
                await audio_processor.stop_playback()
                session_data["ai_speaking"] = False
                await websocket.send_json({
                    "type": "ai_interrupted",
                    "message": "AI interrupted by user"
                })
        
        elif command == "clear_history":
            # Clear conversation history
            session_data["conversation_history"].clear()
            await websocket.send_json({
                "type": "history_cleared",
                "message": "Conversation history cleared"
            })
        
        elif command == "get_status":
            # Send current status
            await websocket.send_json({
                "type": "status",
                "is_speaking": session_data["is_speaking"],
                "ai_speaking": session_data["ai_speaking"],
                "history_length": len(session_data["conversation_history"])
            })
            
    except Exception as e:
        logger.error(f"Error handling text command: {str(e)}")
        await websocket.send_json({
            "type": "error",
            "message": f"Command error: {str(e)}"
        })

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
