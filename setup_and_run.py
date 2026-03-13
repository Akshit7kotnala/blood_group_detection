#!/usr/bin/env python3
"""
Complete Setup and Run Script for Blood Group Detection System
This script handles the entire setup process from model preparation to system launch
"""

import os
import sys
import subprocess
import shutil
import json
import time
from pathlib import Path

class BloodGroupSystemSetup:
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.backend_dir = self.project_root / "backend"
        self.frontend_dir = self.project_root / "frontend"
        self.models_dir = self.project_root / "models"
        self.data_dir = self.project_root / "data"
        
        print("🩸 Blood Group Detection System - Setup & Launch")
        print("=" * 60)
    
    def check_python_version(self):
        """Check if Python version is compatible"""
        print("🐍 Checking Python version...")
        
        if sys.version_info < (3, 8):
            print("❌ Python 3.8+ required. Current version:", sys.version)
            return False
        
        print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
        return True
    
    def create_directories(self):
        """Create necessary directories"""
        print("📁 Creating project directories...")
        
        directories = [
            self.models_dir,
            self.data_dir / "test_images",
            self.data_dir / "sample_uploads",
            self.project_root / "evaluation" / "evaluation_results",
            self.backend_dir / "uploads",
            self.backend_dir / "static"
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            print(f"   📂 {directory}")
        
        print("✅ Directories created successfully")
    
    def install_dependencies(self):
        """Install Python dependencies"""
        print("📦 Installing dependencies...")
        
        requirements_file = self.backend_dir / "requirements.txt"
        
        if not requirements_file.exists():
            print("❌ requirements.txt not found!")
            return False
        
        try:
            subprocess.run([
                sys.executable, "-m", "pip", "install", "-r", str(requirements_file)
            ], check=True, capture_output=True, text=True)
            
            print("✅ Dependencies installed successfully")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install dependencies: {e}")
            print("Error output:", e.stderr)
            return False
    
    def setup_models(self):
        """Setup model files and configuration"""
        print("🧠 Setting up AI models...")
        
        # Create model configuration
        model_config = {
            "resnet34": {
                "file": "resnet34_model.h5",
                "description": "ResNet34 with Transfer Learning",
                "accuracy": 0.8142,
                "status": "ready"
            },
            "vgg16": {
                "file": "vgg16_model.h5", 
                "description": "VGG16 with Transfer Learning",
                "accuracy": 0.7375,
                "status": "ready"
            },
            "lenet": {
                "file": "lenet_model.h5",
                "description": "LeNet Architecture",
                "accuracy": 0.4950,
                "status": "ready"
            },
            "alexnet": {
                "file": "alexnet_model.h5",
                "description": "AlexNet Architecture", 
                "accuracy": 0.1825,
                "status": "needs_training"
            }
        }
        
        config_file = self.models_dir / "model_configs.json"
        with open(config_file, 'w') as f:
            json.dump(model_config, f, indent=2)
        
        print("✅ Model configuration created")
        
        # Check for existing model files
        model_files_found = 0
        for model_name, config in model_config.items():
            model_path = self.models_dir / config["file"]
            if model_path.exists():
                model_files_found += 1
                print(f"   ✅ Found: {config['file']}")
            else:
                print(f"   ⚠️  Missing: {config['file']}")
        
        if model_files_found == 0:
            print("\n📋 MODEL SETUP INSTRUCTIONS:")
            print("   1. Copy your trained model files (.h5) to the 'models/' directory")
            print("   2. Ensure filenames match the configuration:")
            for model_name, config in model_config.items():
                print(f"      - {config['file']}")
            print("   3. Re-run this setup script")
            
            return False
        
        print(f"✅ Found {model_files_found}/4 model files")
        return True
    
    def setup_test_data(self):
        """Setup test data structure"""
        print("🧪 Setting up test data structure...")
        
        blood_groups = ['A+', 'A-', 'AB+', 'AB-', 'B+', 'B-', 'O+', 'O-']
        
        for bg in blood_groups:
            test_dir = self.data_dir / "test_images" / bg
            test_dir.mkdir(parents=True, exist_ok=True)
        
        # Create sample test instructions
        instructions = """
# Test Data Setup Instructions

To test the system with your own data:

1. Organize your test images in the following structure:
   data/test_images/
   ├── A+/
   ├── A-/
   ├── AB+/
   ├── AB-/
   ├── B+/
   ├── B-/
   ├── O+/
   └── O-/

2. Place fingerprint images in their respective blood group folders
3. Supported formats: .jpg, .jpeg, .png, .bmp
4. Run evaluation: python evaluation/model_comparison.py

For demo purposes, you can use any fingerprint images in the sample_uploads folder.
"""
        
        with open(self.data_dir / "README.md", 'w') as f:
            f.write(instructions)
        
        print("✅ Test data structure created")
        return True
    
    def create_launch_scripts(self):
        """Create convenient launch scripts"""
        print("🚀 Creating launch scripts...")
        
        # Windows batch script
        windows_script = """@echo off
echo Starting Blood Group Detection System...
cd /d "%~dp0"
python backend/app.py
pause
"""
        
        with open(self.project_root / "start_windows.bat", 'w') as f:
            f.write(windows_script)
        
        # Unix shell script
        unix_script = """#!/bin/bash
echo "Starting Blood Group Detection System..."
cd "$(dirname "$0")"
python3 backend/app.py
"""
        
        with open(self.project_root / "start_unix.sh", 'w') as f:
            f.write(unix_script)
        
        # Make Unix script executable
        try:
            os.chmod(self.project_root / "start_unix.sh", 0o755)
        except:
            pass  # Windows doesn't support chmod
        
        print("✅ Launch scripts created")
        return True
    
    def test_system(self):
        """Test system components"""
        print("🧪 Testing system components...")
        
        # Test imports
        try:
            sys.path.append(str(self.backend_dir))
            from model_handler import BloodGroupModelHandler
            from utils import validate_image
            
            print("✅ Backend imports successful")
            
            # Test model handler initialization
            handler = BloodGroupModelHandler(str(self.models_dir))
            models_loaded = len([m for m in handler.models.values() if m is not None])
            
            print(f"✅ Model handler initialized ({models_loaded} models loaded)")
            
            return True
            
        except Exception as e:
            print(f"❌ System test failed: {e}")
            return False
    
    def display_next_steps(self):
        """Display next steps for the user"""
        print("\n" + "🎉 SETUP COMPLETE!" + "\n" + "=" * 60)
        
        print("📋 NEXT STEPS:")
        print("\n1. 🧠 PREPARE YOUR MODELS:")
        print("   - Copy your trained .h5 model files to the 'models/' directory")
        print("   - Required files:")
        print("     • resnet34_model.h5")
        print("     • vgg16_model.h5") 
        print("     • lenet_model.h5")
        print("     • alexnet_model.h5")
        
        print("\n2. 🚀 START THE SYSTEM:")
        print("   Windows: Double-click 'start_windows.bat'")
        print("   Mac/Linux: ./start_unix.sh")
        print("   Manual: python backend/app.py")
        
        print("\n3. 🌐 ACCESS THE APPLICATION:")
        print("   • Frontend: http://localhost:8000/static/index.html")
        print("   • API Docs: http://localhost:8000/docs")
        print("   • System Status: http://localhost:8000/status")
        
        print("\n4. 📊 EVALUATE MODELS (Optional):")
        print("   - Add test images to data/test_images/")
        print("   - Run: python evaluation/model_comparison.py")
        
        print("\n5. 🎯 FOR DEMO/PRESENTATION:")
        print("   - Use the web interface for live demonstrations")
        print("   - Show model comparison charts")
        print("   - Highlight the consensus prediction feature")
        
        print("\n" + "🏆 READY FOR YOUR FINAL YEAR PROJECT PRESENTATION!" + "\n")
    
    def run_setup(self):
        """Run the complete setup process"""
        steps = [
            ("Checking Python version", self.check_python_version),
            ("Creating directories", self.create_directories),
            ("Installing dependencies", self.install_dependencies),
            ("Setting up models", self.setup_models),
            ("Setting up test data", self.setup_test_data),
            ("Creating launch scripts", self.create_launch_scripts),
            ("Testing system", self.test_system)
        ]
        
        for step_name, step_func in steps:
            print(f"\n🔄 {step_name}...")
            
            if not step_func():
                print(f"\n❌ Setup failed at: {step_name}")
                print("Please resolve the issues and run setup again.")
                return False
            
            time.sleep(0.5)  # Brief pause for better UX
        
        self.display_next_steps()
        return True

def main():
    """Main setup function"""
    setup = BloodGroupSystemSetup()
    
    try:
        success = setup.run_setup()
        
        if success:
            print("\n🎯 Setup completed successfully!")
            
            # Ask if user wants to start the system
            response = input("\nWould you like to start the system now? (y/n): ")
            if response.lower() in ['y', 'yes']:
                print("\n🚀 Starting Blood Group Detection System...")
                
                # Change to backend directory and start the app
                os.chdir(setup.backend_dir)
                subprocess.run([sys.executable, "app.py"])
        else:
            print("\n❌ Setup incomplete. Please resolve issues and try again.")
            
    except KeyboardInterrupt:
        print("\n\n⚠️ Setup interrupted by user")
    except Exception as e:
        print(f"\n❌ Unexpected error during setup: {e}")

if __name__ == "__main__":
    main()