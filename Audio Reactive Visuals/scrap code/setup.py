"""
setup.py - Simple Audio Device Selector
"""

import sounddevice as sd
import json
from pathlib import Path

CONFIG_FILE = Path.home() / "Desktop" / "Python Programs" / "djvisualizer" / "Audio Reactive Visuals" / "audio_config.json"

def list_devices():
    """List all input devices"""
    devices = sd.query_devices()
    input_devices = []
    
    print("\nAvailable Audio Input Devices:")
    print("-" * 60)
    
    for i, device in enumerate(devices):
        if device['max_input_channels'] > 0:
            input_devices.append(i)
            print(f"[{i}] {device['name']}")
            print(f"    Channels: {device['max_input_channels']}, Sample Rate: {int(device['default_samplerate'])} Hz")
    
    print("-" * 60)
    return input_devices

def save_config(device_id, device_name, sample_rate):
    """Save device configuration"""
    config = {
        'device_id': device_id,
        'device_name': device_name,
        'sample_rate': sample_rate
    }
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)
    print(f"\nConfiguration saved to: {CONFIG_FILE}")

def load_config():
    """Load saved configuration"""
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return None

def main():
    # Check for existing config
    config = load_config()
    if config:
        print(f"\nCurrent device: [{config['device_id']}] {config['device_name']}")
        change = input("Change device? (y/n): ").strip().lower()
        if change != 'y':
            print("Using existing configuration")
            return
    
    # List devices
    input_devices = list_devices()
    
    # Get selection
    while True:
        try:
            device_id = int(input("\nEnter device index: ").strip())
            if device_id in input_devices:
                device_info = sd.query_devices(device_id)
                save_config(
                    device_id,
                    device_info['name'],
                    int(device_info['default_samplerate'])
                )
                print(f"\nSelected: [{device_id}] {device_info['name']}")
                break
            else:
                print("Invalid device index")
        except ValueError:
            print("Please enter a number")

if __name__ == "__main__":
    main()