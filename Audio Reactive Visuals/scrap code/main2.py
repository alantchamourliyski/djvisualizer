"""
main.py - Visualizer Launcher
Select which visualizer to run
"""

import os
import sys
import subprocess
from pathlib import Path

# Get the directory where main.py is located
SCRIPT_DIR = Path(__file__).parent

def find_visualizers():
    """Find all visualizer_*.py files in the directory"""
    visualizers = []
    for file in SCRIPT_DIR.glob("visualizer_*.py"):
        visualizers.append(file.name)
    return sorted(visualizers)

def display_menu(visualizers):
    """Display visualizer selection menu"""
    print("\n" + "="*60)
    print("DJ AUDIO VISUALIZER - SELECT VISUALIZER")
    print("="*60)
    
    if not visualizers:
        print("\n❌ No visualizer files found!")
        print("   Expected files: visualizer_*.py")
        return None
    
    print("\nAvailable Visualizers:")
    print("-"*60)
    
    for i, viz in enumerate(visualizers, 1):
        # Get description from filename
        name = viz.replace("visualizer_", "").replace(".py", "").replace("_", " ").title()
        print(f"  [{i}] {name}")
        print(f"      File: {viz}")
    
    print("-"*60)
    return visualizers

def main():
    # Find visualizers
    visualizers = find_visualizers()
    
    # Display menu
    visualizers = display_menu(visualizers)
    
    if not visualizers:
        return
    
    # Get selection
    while True:
        try:
            choice = input("\nSelect visualizer (1-{}) or 'q' to quit: ".format(len(visualizers))).strip()
            
            if choice.lower() == 'q':
                print("Goodbye!")
                return
            
            choice_num = int(choice)
            if 1 <= choice_num <= len(visualizers):
                selected = visualizers[choice_num - 1]
                break
            else:
                print(f"❌ Please enter a number between 1 and {len(visualizers)}")
        except ValueError:
            print("❌ Please enter a valid number")
    
    # Run selected visualizer
    viz_path = SCRIPT_DIR / selected
    print(f"\n🚀 Launching {selected}...")
    print("="*60)
    
    try:
        subprocess.run([sys.executable, str(viz_path)])
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted")
    except Exception as e:
        print(f"\n❌ Error launching visualizer: {e}")
    
    print("\n✅ Visualizer closed")
    print("="*60)

if __name__ == "__main__":
    main()