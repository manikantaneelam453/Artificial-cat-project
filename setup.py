#!/usr/bin/env python3
"""
Setup script for Artificial Cat Project
"""

import os
import sys
import subprocess
import platform
import venv
from pathlib import Path

def run_command(cmd, description):
    """Run a shell command with error handling"""
    print(f"\n🔧 {description}...")
    try:
        result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        print(f"   ✅ Success")
        return True
    except subprocess.CalledProcessError as e:
        print(f"   ❌ Failed: {e}")
        print(f"   Output: {e.stdout}")
        print(f"   Error: {e.stderr}")
        return False

def check_python():
    """Check Python version"""
    print("🐍 Checking Python version...")
    if sys.version_info < (3, 8):
        print(f"   ❌ Python 3.8+ required, found {sys.version}")
        return False
    print(f"   ✅ Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    return True

def create_virtual_env():
    """Create virtual environment"""
    venv_path = Path("venv")
    
    if venv_path.exists():
        print("   ✅ Virtual environment already exists")
        
        # Check if venv is properly created
        if platform.system() == "Windows":
            pip_path = venv_path / "Scripts" / "pip.exe"
        else:
            pip_path = venv_path / "bin" / "pip"
            
        if not pip_path.exists():
            print("   ⚠️  Virtual environment exists but pip not found, recreating...")
            import shutil
            shutil.rmtree(venv_path)
        else:
            return True
    
    print("   Creating virtual environment...")
    
    try:
        # Use the built-in venv module for better compatibility
        builder = venv.EnvBuilder(with_pip=True)
        builder.create("venv")
        print("   ✅ Virtual environment created")
        return True
    except Exception as e:
        print(f"   ❌ Failed to create virtual environment: {e}")
        return False

def get_pip_command():
    """Get the correct pip command for the platform"""
    if platform.system() == "Windows":
        # Check both possible locations
        pip_paths = [
            Path("venv") / "Scripts" / "pip.exe",
            Path("venv") / "Scripts" / "pip3.exe",
            Path("venv") / "Scripts" / "python.exe"  # Use python -m pip as fallback
        ]
        
        for pip_path in pip_paths:
            if pip_path.exists():
                return str(pip_path)
        
        # Fallback: use python -m pip
        return str(Path("venv") / "Scripts" / "python.exe") + " -m pip"
    else:
        # Unix/Linux/Mac
        return "venv/bin/pip"

def install_dependencies():
    """Install Python dependencies"""
    # Get the correct pip command
    pip_cmd = get_pip_command()
    
    print(f"   Using pip command: {pip_cmd}")
    
    # First check if requirements.txt exists
    if not Path("requirements.txt").exists():
        print("   ❌ requirements.txt not found")
        return False
    
    commands = [
        (f"{pip_cmd} install --upgrade pip", "Upgrading pip"),
        (f"{pip_cmd} install -r requirements.txt", "Installing dependencies")
    ]
    
    success = True
    for cmd, desc in commands:
        if not run_command(cmd, desc):
            success = False
            # Try alternative approach if direct pip fails
            if "python.exe" in pip_cmd and "-m pip" in pip_cmd:
                print("   Trying alternative installation method...")
                # Try using the system python with venv
                python_exe = str(Path("venv") / "Scripts" / "python.exe")
                alt_cmd = f'{python_exe} -m pip install -r requirements.txt'
                run_command(alt_cmd, "Alternative dependency installation")
    
    return success

def download_assets():
    """Download or create necessary assets"""
    assets_dir = Path("assets")
    assets_dir.mkdir(exist_ok=True)
    
    subdirs = ["sounds", "images", "data", "models"]
    for subdir in subdirs:
        (assets_dir / subdir).mkdir(exist_ok=True)
    
    # Create placeholder files
    placeholder_files = [
        ("assets/data/behavior_log.csv", "timestamp,action,reward\n"),
        ("assets/models/README.md", "# Model files will be stored here\n"),
        ("assets/images/README.md", "# Image assets will be stored here\n")
    ]
    
    for filepath, content in placeholder_files:
        if not Path(filepath).exists():
            with open(filepath, 'w') as f:
                f.write(content)
    
    print("📁 Created asset directories")
    return True

def setup_hardware():
    """Setup hardware dependencies (optional)"""
    print("🔌 Checking hardware dependencies...")
    
    if platform.system() == "Linux":
        # Check for Raspberry Pi
        try:
            with open('/proc/cpuinfo', 'r') as f:
                if 'Raspberry Pi' in f.read():
                    print("   ✅ Raspberry Pi detected")
                    
                    # Install hardware dependencies
                    commands = [
                        "sudo apt-get update",
                        "sudo apt-get install -y python3-smbus i2c-tools libopenblas-dev libatlas-base-dev",
                        "sudo raspi-config nonint do_i2c 0",  # Enable I2C
                        "sudo raspi-config nonint do_serial 0",  # Enable serial
                    ]
                    
                    for cmd in commands:
                        run_command(cmd, f"Running: {cmd[:30]}...")
                    
                    return True
        except:
            pass
    
    print("   ℹ️  Hardware setup skipped (not Raspberry Pi)")
    return True

def create_shortcuts():
    """Create shortcut scripts"""
    print("🚀 Creating shortcut scripts...")
    
    scripts = {
        "run_cat.py": """#!/usr/bin/env python3
import sys
sys.path.insert(0, '.')
from src.main import ArtificialCatApp

if __name__ == "__main__":
    app = ArtificialCatApp()
    app.run()
""",
        
        "run_hardware.py": """#!/usr/bin/env python3
import sys
sys.path.insert(0, '.')
from hardware.cat_controller import RoboticCatController

if __name__ == "__main__":
    cat = RoboticCatController()
    cat.run_interactive()
""",
        
        "train_model.py": """#!/usr/bin/env python3
print("Training module coming soon!")
# Future: Add machine learning training script
"""
    }
    
    for filename, content in scripts.items():
        with open(filename, 'w') as f:
            f.write(content)
        
        # Make executable on Unix
        if platform.system() != "Windows":
            os.chmod(filename, 0o755)
        
        print(f"   Created: {filename}")
    
    return True

def check_and_fix_venv():
    """Check if virtual environment is properly set up and fix if needed"""
    print("🔍 Checking virtual environment...")
    
    if platform.system() == "Windows":
        # Check for pip.exe in Scripts folder
        pip_exe = Path("venv") / "Scripts" / "pip.exe"
        python_exe = Path("venv") / "Scripts" / "python.exe"
        
        if not pip_exe.exists() and python_exe.exists():
            print("   ⚠️  pip.exe missing but python.exe exists")
            print("   Installing pip using ensurepip...")
            
            # Use python -m ensurepip
            cmd = f'"{python_exe}" -m ensurepip --upgrade --default-pip'
            if run_command(cmd, "Ensuring pip is installed"):
                print("   ✅ pip installed")
                return True
            else:
                print("   ❌ Failed to install pip")
                return False
        elif not python_exe.exists():
            print("   ❌ Virtual environment is corrupted")
            return False
        else:
            print("   ✅ Virtual environment looks good")
            return True
    
    return True

def main():
    """Main setup function"""
    print("=" * 60)
    print("🐱 ARTIFICIAL CAT PROJECT - SETUP")
    print("=" * 60)
    
    steps = [
        ("Checking Python", check_python),
        ("Creating virtual environment", create_virtual_env),
        ("Checking virtual environment", check_and_fix_venv),
        ("Installing dependencies", install_dependencies),
        ("Downloading assets", download_assets),
        ("Setting up hardware", setup_hardware),
        ("Creating shortcuts", create_shortcuts)
    ]
    
    success = True
    for step_name, step_func in steps:
        print(f"\n📋 Step: {step_name}")
        if not step_func():
            print(f"\n❌ Setup failed at: {step_name}")
            success = False
            break
    
    if success:
        print("\n" + "=" * 60)
        print("🎉 SETUP COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        print("\nTo run the virtual cat:")
        if platform.system() == "Windows":
            print("  venv\\Scripts\\activate")
        else:
            print("  source venv/bin/activate")
        print("  python run_cat.py")
        print("\nFor robotic cat (hardware required):")
        print("  python run_hardware.py")
        print("\nFor more information, see README.md")
    else:
        print("\n❌ Setup failed. Please check the errors above.")
        
        # Provide troubleshooting tips
        print("\n🔧 Troubleshooting tips:")
        print("1. Delete the 'venv' folder and run setup.py again")
        print("2. Make sure you have Python 3.8 or newer installed")
        print("3. Run as administrator if you have permission issues")
        print("4. Check if Python is in your PATH environment variable")
        
        sys.exit(1)

if __name__ == "__main__":
    main()