#!/usr/bin/env python3
"""
StudyMate Voice - Text-to-Speech Module
Handles text-to-speech conversion with caching and multi-language support
"""

from gtts import gTTS
import pygame
import io
import os
import hashlib
from pathlib import Path
import logging
import tempfile
import threading
import time

class TextToSpeechHandler:
    """
    Handles text-to-speech conversion with caching and optimization
    """
    
    def __init__(self, cache_size=50, audio_dir="audio_files"):
        """
        Initialize TTS handler
        
        Args:
            cache_size (int): Maximum number of cached audio files
            audio_dir (str): Directory to store cached audio files
        """
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        
        # Initialize pygame mixer
        self._initialize_pygame()
        
        # Cache settings
        self.cache_size = cache_size
        self.audio_dir = Path(audio_dir)
        self.audio_dir.mkdir(exist_ok=True)
        
        # In-memory cache for quick access
        self.memory_cache = {}
        self.cache_usage = {}  # Track usage for LRU eviction
        
        # Supported languages
        self.supported_languages = {
            'en': 'English',
            'es': 'Spanish',
            'fr': 'French',
            'de': 'German',
            'hi': 'Hindi',
            'te': 'Telugu',
            'ta': 'Tamil',
            'mr': 'Marathi',
            'gu': 'Gujarati',
            'bn': 'Bengali'
        }
        
        # TTS settings
        self.default_language = 'en'
        self.default_slow = False
        
        self.logger.info("✅ TextToSpeechHandler initialized")
    
    def _initialize_pygame(self):
        """Initialize pygame mixer with optimal settings"""
        
        try:
            # Initialize with specific settings for better audio quality
            pygame.mixer.pre_init(
                frequency=22050,    # Sample rate
                size=-16,          # 16-bit audio
                channels=2,        # Stereo
                buffer=512         # Small buffer for responsiveness
            )
            pygame.mixer.init()
            
            self.logger.info("✅ Pygame mixer initialized")
            
        except Exception as e:
            self.logger.error(f"❌ Pygame mixer initialization failed: {e}")
            raise
    
    def _generate_cache_key(self, text, language='en', slow=False):
        """
        Generate unique cache key for text and settings
        
        Args:
            text (str): Text to convert
            language (str): Language code
            slow (bool): Whether to use slow speech
            
        Returns:
            str: Cache key
        """
        
        # Create hash of text and parameters
        cache_string = f"{text}_{language}_{slow}"
        return hashlib.md5(cache_string.encode()).hexdigest()
    
    def _get_cached_audio(self, cache_key):
        """
        Get cached audio file
        
        Args:
            cache_key (str): Cache key
            
        Returns:
            str: Path to cached audio file or None
        """
        
        # Check memory cache first
        if cache_key in self.memory_cache:
            self.cache_usage[cache_key] = time.time()
            return self.memory_cache[cache_key]
        
        # Check disk cache
        cache_file = self.audio_dir / f"{cache_key}.mp3"
        if cache_file.exists():
            self.memory_cache[cache_key] = str(cache_file)
            self.cache_usage[cache_key] = time.time()
            return str(cache_file)
        
        return None
    
    def _cache_audio(self, cache_key, audio_data):
        """
        Cache audio data to disk and memory
        
        Args:
            cache_key (str): Cache key
            audio_data (bytes): Audio data to cache
            
        Returns:
            str: Path to cached file
        """
        
        try:
            # Save to disk
            cache_file = self.audio_dir / f"{cache_key}.mp3"
            
            with open(cache_file, 'wb') as f:
                f.write(audio_data)
            
            # Add to memory cache
            self.memory_cache[cache_key] = str(cache_file)
            self.cache_usage[cache_key] = time.time()
            
            # Clean up old cache if needed
            self._cleanup_cache()
            
            self.logger.debug(f"📁 Cached audio: {cache_key}")
            return str(cache_file)
            
        except Exception as e:
            self.logger.error(f"❌ Failed to cache audio: {e}")
            return None
    
    def _cleanup_cache(self):
        """Clean up old cache entries to maintain cache size limit"""
        
        if len(self.memory_cache) <= self.cache_size:
            return
        
        try:
            # Sort by usage time (LRU)
            sorted_cache = sorted(
                self.cache_usage.items(), 
                key=lambda x: x[1]
            )
            
            # Remove oldest entries
            entries_to_remove = len(self.memory_cache) - self.cache_size
            
            for cache_key, _ in sorted_cache[:entries_to_remove]:
                # Remove from memory cache
                if cache_key in self.memory_cache:
                    cache_file = Path(self.memory_cache[cache_key])
                    
                    # Remove file if it exists
                    if cache_file.exists():
                        cache_file.unlink()
                    
                    del self.memory_cache[cache_key]
                    del self.cache_usage[cache_key]
            
            self.logger.debug(f"🧹 Cleaned up {entries_to_remove} cache entries")
            
        except Exception as e:
            self.logger.error(f"❌ Cache cleanup failed: {e}")
    
    def generate_speech(self, text, language='en', slow=False):
        """
        Generate speech audio from text
        
        Args:
            text (str): Text to convert to speech
            language (str): Language code
            slow (bool): Whether to use slow speech
            
        Returns:
            str: Path to audio file or None if failed
        """
        
        if not text.strip():
            self.logger.warning("⚠️ Empty text provided for TTS")
            return None
        
        # Validate language
        if language not in self.supported_languages:
            self.logger.warning(f"⚠️ Unsupported language: {language}, using English")
            language = 'en'
        
        # Check cache first
        cache_key = self._generate_cache_key(text, language, slow)
        cached_file = self._get_cached_audio(cache_key)
        
        if cached_file:
            self.logger.debug(f"✅ Using cached audio: {cache_key}")
            return cached_file
        
        try:
            self.logger.info(f"🗣️ Generating speech: '{text[:50]}...' ({language})")
            
            # Generate TTS
            tts = gTTS(text=text, lang=language, slow=slow)
            
            # Save to memory buffer
            audio_buffer = io.BytesIO()
            tts.write_to_fp(audio_buffer)
            audio_data = audio_buffer.getvalue()
            
            # Cache the audio
            audio_file = self._cache_audio(cache_key, audio_data)
            
            if audio_file:
                self.logger.info("✅ Speech generation successful")
                return audio_file
            else:
                self.logger.error("❌ Failed to cache generated speech