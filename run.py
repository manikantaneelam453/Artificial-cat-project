#!/usr/bin/env python3
"""
Main entry point for Artificial Cat Project
Author: [Your Name]
Date: [Date]
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

def main():
    """Main entry point"""
    print("=" * 50)
    print("🐱 ARTIFICIAL CAT PROJECT")
    print("=" * 50)
    
    from src.main import ArtificialCatApp
    
    app = ArtificialCatApp()
    app.run()

if __name__ == "__main__":
    main()