#!/usr/bin/env python3
"""
StudyMate Voice - Model Downloader
Downloads and extracts Vosk speech recognition models
"""

import os
import requests
import zipfile
from pathlib import Path
import sys

def download_vosk_model(model_name="vosk-model-en-us-0.22", force_download=False):
    """
    Download and extract Vosk model for speech recognition
    
    Args:
        model_name (str): Name of the Vosk model to download
        force_download (bool): Force re-download even if model exists
    
    Returns:
        str: Path to the extracted model directory
    """
    
    # Model URLs
    model_urls = {
        "vosk-model-en-us-0.22": "https://alphacephei.com/vosk/models/vosk-model-en-us-0.22.zip",
        "vosk-model-small-en-us-0.15": "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
        "vosk-model-en-in-0.5": "https://alphacephei.com/vosk/models/vosk-model-en-in-0.5.zip"
    }
    
    if model_name not in model_urls:
        print(f"❌ Model {model_name} not available")
        print(f"Available models: {list(model_urls.keys())}")
        return None
    
    # Setup paths
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    
    model_zip_path = models_dir / f"{model_name}.zip"
    model_extract_path = models_dir / model_name
    
    # Check if model already exists
    if model_extract_path.exists() and not force_download:
        print(f"✅ Model {model_name} already exists at {model_extract_path}")
        return str(model_extract_path)
    
    print(f"📥 Downloading {model_name}...")
    
    try:
        # Download model
        response = requests.get(model_urls[model_name], stream=True)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        
        with open(model_zip_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    
                    # Show progress
                    if total_size > 0:
                        progress = (downloaded / total_size) * 100
                        print(f"\r📊 Progress: {progress:.1f}%", end="", flush=True)
        
        print(f"\n✅ Download completed: {model_zip_path}")
        
        # Extract model
        print(f"📂 Extracting {model_name}...")
        
        with zipfile.ZipFile(model_zip_path, 'r') as zip_ref:
            zip_ref.extractall(models_dir)
        
        print(f"✅ Model extracted to: {model_extract_path}")
        
        # Clean up zip file
        model_zip_path.unlink()
        print("🧹 Cleaned up zip file")
        
        return str(model_extract_path)
        
    except requests.RequestException as e:
        print(f"❌ Download failed: {e}")
        return None
        
    except zipfile.BadZipFile as e:
        print(f"❌ Extraction failed: {e}")
        return None
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return None

def main():
    """Main function to download models"""
    
    print("🎤 StudyMate Voice - Model Downloader")
    print("=" * 40)
    
    # Download default English model
    model_path = download_vosk_model("vosk-model-en-us-0.22")
    
    if model_path:
        print(f"\n🎉 Setup complete!")
        print(f"Model location: {model_path}")
        print("\nYou can now run the main application:")
        print("streamlit run app.py")
    else:
        print("\n❌ Setup failed. Please check your internet connection and try again.")
        sys.exit(1)

if __name__ == "__main__":
    main()