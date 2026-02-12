#!/usr/bin/env python3
"""
Deployment script for Artificial Cat Project
"""

import os
import sys
import shutil
import zipfile
from pathlib import Path
from datetime import datetime

def create_deployment_package():
    """Create deployment package"""
    print("📦 Creating deployment package...")
    
    # Create deployment directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    deploy_dir = Path(f"deploy/artificial_cat_{timestamp}")
    deploy_dir.mkdir(parents=True, exist_ok=True)
    
    # Files to include
    include_patterns = [
        "*.py",
        "*.yaml",
        "*.md",
        "requirements.txt",
        "setup.py"
    ]
    
    # Directories to include
    include_dirs = [
        "src",
        "assets",
        "docs"
    ]
    
    # Copy files
    for pattern in include_patterns:
        for file in Path(".").glob(pattern):
            if file.is_file():
                shutil.copy2(file, deploy_dir / file.name)
                print(f"  Copied: {file}")
    
    # Copy directories
    for dir_name in include_dirs:
        src_dir = Path(dir_name)
        if src_dir.exists():
            dst_dir = deploy_dir / dir_name
            shutil.copytree(src_dir, dst_dir, dirs_exist_ok=True)
            print(f"  Copied directory: {dir_name}")
    
    # Create README
    create_readme(deploy_dir)
    
    # Create zip file
    zip_path = Path(f"deploy/artificial_cat_{timestamp}.zip")
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(deploy_dir):
            for file in files:
                file_path = Path(root) / file
                arcname = file_path.relative_to(deploy_dir.parent)
                zipf.write(file_path, arcname)
    
    print(f"\n✅ Deployment package created: {zip_path}")
    print(f"   Size: {zip_path.stat().st_size / 1024 / 1024:.2f} MB")
    
    return zip_path

def create_readme(deploy_dir):
    """Create deployment README"""
    readme_content = """# 🐱 Artificial Cat Project - Deployment Package

## 📋 Contents
This package contains a complete implementation of the Artificial Cat Project,
including both software and hardware components.

## 🚀 Quick Start

### Software Installation
1. Install Python 3.8 or higher
2. Run: `python setup.py`
3. Activate virtual environment:
   - Windows: `venv\\Scripts\\activate`
   - macOS/Linux: `source venv/bin/activate`
4. Run: `python run_cat.py`

### Hardware Setup (Optional)
1. Assemble the robotic cat using the instructions in `hardware/`
2. Connect all components as per circuit diagram
3. Run: `python run_hardware.py`

## 📁 Directory Structure
artificial_cat/
├── src/ # Source code
├── assets/ # Sound and image assets
├── hardware/ # Hardware schematics and code
├── docs/ # Documentation
├── requirements.txt # Python dependencies
├── setup.py # Installation script
└── README.md # This file

## 🔧 Requirements
- Python 3.8+
- Camera (for vision features)
- Microphone (for audio features)
- Raspberry Pi/Arduino (for hardware version)

## 📞 Support
For issues or questions, please check the documentation or
contact the development team.

---
🎮 Enjoy your Artificial Cat!
"""

    with open(deploy_dir / "README.md", 'w') as f:
        f.write(readme_content)

def main():
    """Main deployment function"""
    print("=" * 60)
    print("🚀 ARTIFICIAL CAT PROJECT - DEPLOYMENT")
    print("=" * 60)
    
    # Clean old deployments
    if Path("deploy").exists():
        shutil.rmtree("deploy")
    
    # Create deployment package
    zip_file = create_deployment_package()
    
    print("\n" + "=" * 60)
    print("🎉 DEPLOYMENT COMPLETE!")
    print("=" * 60)
    print(f"\nPackage: {zip_file}")
    print("\nNext steps:")
    print("1. Share the zip file with your team")
    print("2. Upload to GitHub/GitLab")
    print("3. Submit as project deliverable")
    print("4. Present at exhibition!")

if __name__ == "__main__":
    main()