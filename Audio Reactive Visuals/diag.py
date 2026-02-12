"""
Audio Device Diagnostic Tool
Helps identify which device is actually receiving audio from your DJ controller
"""

import sounddevice as sd
import numpy as np
import time

def test_device(device_id, duration=3):
    """Test a specific device and show if audio is detected"""
    print(f"\nTesting device {device_id}...")
    
    try:
        device_info = sd.query_devices(device_id)
        print(f"Device: {device_info['name']}")
        print(f"Channels: {device_info['max_input_channels']}")
        print(f"Sample Rate: {device_info['default_samplerate']} Hz")
        
        # Try to record
        sample_rate = int(device_info['default_samplerate'])
        channels = min(2, device_info['max_input_channels'])
        
        print(f"\nRecording for {duration} seconds...")
        print(">>> PLAY AUDIO NOW IN YOUR DJ SOFTWARE <<<")
        
        recording = sd.rec(int(duration * sample_rate), 
                          samplerate=sample_rate, 
                          channels=channels,
                          device=device_id)
        sd.wait()
        
        # Analyze the recording
        if channels == 2:
            left = recording[:, 0]
            right = recording[:, 1]
        else:
            left = right = recording[:, 0]
        
        # Calculate levels
        rms_left = np.sqrt(np.mean(left**2))
        rms_right = np.sqrt(np.mean(right**2))
        peak_left = np.max(np.abs(left))
        peak_right = np.max(np.abs(right))
        
        print(f"\n{'='*60}")
        print(f"RESULTS:")
        print(f"  Left Channel  - RMS: {rms_left:.4f}, Peak: {peak_left:.4f}")
        print(f"  Right Channel - RMS: {rms_right:.4f}, Peak: {peak_right:.4f}")
        
        # Determine if audio was detected
        threshold = 0.001  # Very low threshold
        if peak_left > threshold or peak_right > threshold:
            print(f"  Status: ✅ AUDIO DETECTED!")
            if peak_left > 0.01 or peak_right > 0.01:
                print(f"  Signal: 🔊 GOOD signal level")
            else:
                print(f"  Signal: 🔉 Weak but present")
        else:
            print(f"  Status: ❌ NO AUDIO (silence or noise only)")
        print(f"{'='*60}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing device: {e}")
        return False

def main():
    print("="*60)
    print("AUDIO DEVICE DIAGNOSTIC TOOL")
    print("="*60)
    print("\nThis will help you find which device has your controller audio")
    print("\n⚠️  IMPORTANT: Start playing audio in your DJ software NOW")
    print("    and keep it playing during all tests!")
    print("="*60)
    
    input("\nPress ENTER when audio is playing...")
    
    # List all input devices
    print("\n" + "="*60)
    print("AVAILABLE INPUT DEVICES:")
    print("="*60)
    
    devices = sd.query_devices()
    input_devices = []
    
    for i, device in enumerate(devices):
        if device['max_input_channels'] > 0:
            input_devices.append(i)
            print(f"[{i}] {device['name']}")
    
    print("="*60)
    
    # Ask user what to test
    print("\nOptions:")
    print("  1. Test ALL input devices (recommended)")
    print("  2. Test a specific device")
    print("  3. Test only devices with 'Hercules', 'VoiceMeeter', or 'Primary' in name")
    
    choice = input("\nEnter choice (1-3): ").strip()
    
    devices_to_test = []
    
    if choice == "1":
        devices_to_test = input_devices
    elif choice == "2":
        device_id = int(input("Enter device ID to test: "))
        devices_to_test = [device_id]
    elif choice == "3":
        for dev_id in input_devices:
            name = devices[dev_id]['name'].lower()
            if any(keyword in name for keyword in ['hercules', 'voicemeeter', 'primary', 'stereo mix', 'wave']):
                devices_to_test.append(dev_id)
    else:
        print("Invalid choice, testing all devices")
        devices_to_test = input_devices
    
    # Test each device
    print(f"\n{'='*60}")
    print(f"TESTING {len(devices_to_test)} DEVICE(S)")
    print(f"{'='*60}")
    
    results = []
    
    for dev_id in devices_to_test:
        success = test_device(dev_id, duration=3)
        if success:
            results.append(dev_id)
        time.sleep(0.5)
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print("\nDevices that were tested successfully:")
    for dev_id in results:
        print(f"  [{dev_id}] {devices[dev_id]['name']}")
    
    print("\n💡 TIP: Look for devices marked '✅ AUDIO DETECTED' above")
    print("    Use that device ID in the main plotter script!")
    print("="*60)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nStopped by user")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()