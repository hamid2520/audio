"""
Large Language Model Module
Handles AI conversation using Google Gemini
"""
import asyncio
import logging
from typing import List, Dict, Any, Optional
import google.generativeai as genai

logger = logging.getLogger(__name__)

class LLMProcessor:
    """Handles LLM interactions for conversation AI"""
    
    def __init__(self, settings):
        self.settings = settings
        self.model = None
        self.chat_session = None
        self.system_prompt = self._get_system_prompt()
        
    async def initialize(self):
        """Initialize the LLM client"""
        try:
            logger.info("Initializing LLM processor...")
            
            if not self.settings.google_api_key:
                raise ValueError("Google API key not provided")
            
            # Configure Gemini
            genai.configure(api_key=self.settings.google_api_key)
            
            # Initialize model
            self.model = genai.GenerativeModel(
                model_name=self.settings.llm_model,
                generation_config={
                    "temperature": self.settings.llm_temperature,
                    "max_output_tokens": self.settings.llm_max_tokens,
                    "top_p": 0.9,
                    "top_k": 40
                }
            )
            
            logger.info("LLM processor initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize LLM processor: {str(e)}")
            raise
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the AI assistant"""
        return """You are a helpful, friendly AI assistant engaged in a natural voice conversation with a human. 

Key guidelines for your responses:
- Keep responses conversational and natural, as if speaking aloud
- Be concise but informative - aim for 1-3 sentences for most responses
- Use a warm, friendly tone that's appropriate for voice interaction
- Avoid overly formal language or complex formatting
- If asked about something you're unsure about, it's okay to say you don't know
- Feel free to ask follow-up questions to continue the conversation
- Remember this is a real-time voice chat, so keep responses flowing naturally

You're having a spoken conversation, so make your responses sound natural when read aloud."""
    
    async def generate_response(self, user_input: str, conversation_history: List[Dict[str, Any]]) -> Optional[str]:
        """Generate AI response to user input"""
        try:
            if not self.model:
                logger.error("LLM model not initialized")
                return None
            
            logger.debug(f"Generating response for: {user_input[:50]}...")
            
            # Prepare conversation context
            conversation_context = self._prepare_conversation_context(user_input, conversation_history)
            
            # Generate response
            response = await self._generate_with_retry(conversation_context)
            
            if response:
                logger.debug(f"Generated response: {response[:50]}...")
                return response.strip()
            
            return None
            
        except Exception as e:
            logger.error(f"Error generating LLM response: {str(e)}")
            return "I'm sorry, I'm having trouble processing that right now. Could you try again?"
    
    def _prepare_conversation_context(self, user_input: str, history: List[Dict[str, Any]]) -> str:
        """Prepare conversation context for the LLM"""
        try:
            # Start with system prompt
            context = f"System: {self.system_prompt}\n\n"
            
            # Add recent conversation history (last 10 messages to keep context manageable)
            recent_history = history[-10:] if len(history) > 10 else history
            
            for message in recent_history:
                role = message.get("role", "user")
                content = message.get("content", "")
                
                if role == "user":
                    context += f"Human: {content}\n"
                elif role == "assistant":
                    context += f"AI: {content}\n"
            
            # Add current user input
            context += f"Human: {user_input}\nAI: "
            
            return context
            
        except Exception as e:
            logger.error(f"Error preparing conversation context: {str(e)}")
            return f"System: {self.system_prompt}\n\nHuman: {user_input}\nAI: "
    
    async def _generate_with_retry(self, context: str, max_retries: int = 3) -> Optional[str]:
        """Generate response with retry logic"""
        for attempt in range(max_retries):
            try:
                # Run in executor to avoid blocking
                response = await asyncio.get_event_loop().run_in_executor(
                    None, self._sync_generate, context
                )
                
                if response:
                    return self._clean_response(response)
                
            except Exception as e:
                logger.warning(f"LLM generation attempt {attempt + 1} failed: {str(e)}")
                if attempt == max_retries - 1:
                    logger.error(f"All LLM generation attempts failed")
                    return None
                
                # Wait before retry
                await asyncio.sleep(1.0 * (attempt + 1))
        
        return None
    
    def _sync_generate(self, context: str) -> Optional[str]:
        """Synchronous generation method"""
        try:
            # Use the simpler generate_content method
            response = self.model.generate_content(context)
            
            if response and response.text:
                return response.text
            
            return None
            
        except Exception as e:
            logger.error(f"Sync generation error: {str(e)}")
            raise
    
    def _clean_response(self, response: str) -> str:
        """Clean and format the AI response"""
        try:
            # Remove any unwanted prefixes or suffixes
            cleaned = response.strip()
            
            # Remove common AI response prefixes
            prefixes_to_remove = ["AI: ", "Assistant: ", "AI Assistant: "]
            for prefix in prefixes_to_remove:
                if cleaned.startswith(prefix):
                    cleaned = cleaned[len(prefix):].strip()
            
            # Ensure response isn't too long for voice
            if len(cleaned) > 500:
                # Try to find a natural breaking point
                sentences = cleaned.split('. ')
                truncated = ""
                for sentence in sentences:
                    if len(truncated + sentence + '. ') <= 400:
                        truncated += sentence + '. '
                    else:
                        break
                
                if truncated:
                    cleaned = truncated.strip()
                else:
                    cleaned = cleaned[:400] + "..."
            
            return cleaned
            
        except Exception as e:
            logger.error(f"Error cleaning response: {str(e)}")
            return response.strip()
    
    async def cleanup(self):
        """Clean up LLM processor resources"""
        try:
            logger.info("Cleaning up LLM processor...")
            
            # Reset session
            self.chat_session = None
            self.model = None
            
            logger.info("LLM processor cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during LLM processor cleanup: {str(e)}")
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model"""
        return {
            "model_name": self.settings.llm_model,
            "temperature": self.settings.llm_temperature,
            "max_tokens": self.settings.llm_max_tokens,
            "initialized": self.model is not None
        }
