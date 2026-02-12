"""
Real-time Audio Plotter for Hercules Impulse 300 DJ Controller
Enhanced with VoiceMeeter support and flexible routing options
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import sounddevice as sd
from scipy import signal
import queue
import sys

# Configuration
SAMPLE_RATE = 48000  # Hercules controllers typically use 48kHz
BLOCK_SIZE = 2048    # Number of frames per block
CHANNELS = 2         # Stereo audio
UPDATE_INTERVAL = 50 # Milliseconds between plot updates

# Create a queue to store audio data
audio_queue = queue.Queue()

def audio_callback(indata, frames, time, status):
    """Callback function called by sounddevice for each audio block"""
    if status:
        print(f"Status: {status}")
    # Put a copy of the audio data in the queue
    audio_queue.put(indata.copy())

def list_audio_devices():
    """List all available audio input devices with categorization"""
    print("\n" + "="*70)
    print("AVAILABLE AUDIO DEVICES")
    print("="*70)
    
    devices = sd.query_devices()
    hercules_devices = []
    voicemeeter_devices = []
    other_devices = []
    
    for i, device in enumerate(devices):
        if device['max_input_channels'] > 0:
            device_info = {
                'id': i,
                'name': device['name'],
                'channels': device['max_input_channels'],
                'sample_rate': device['default_samplerate']
            }
            
            name_lower = device['name'].lower()
            if 'hercules' in name_lower or 'impulse' in name_lower:
                hercules_devices.append(device_info)
            elif 'voicemeeter' in name_lower or 'vb-audio' in name_lower:
                voicemeeter_devices.append(device_info)
            else:
                other_devices.append(device_info)
    
    # Display Hercules devices
    if hercules_devices:
        print("\n🎧 HERCULES DEVICES (Direct Controller Input):")
        print("-" * 70)
        for dev in hercules_devices:
            print(f"  [{dev['id']}] {dev['name']}")
            print(f"      Channels: {dev['channels']}, Sample Rate: {dev['sample_rate']} Hz")
            print(f"      Use this to: Capture direct from controller hardware")
    
    # Display VoiceMeeter devices
    if voicemeeter_devices:
        print("\n🎚️  VOICEMEETER DEVICES (Virtual Audio Routing):")
        print("-" * 70)
        for dev in voicemeeter_devices:
            print(f"  [{dev['id']}] {dev['name']}")
            print(f"      Channels: {dev['channels']}, Sample Rate: {dev['sample_rate']} Hz")
            if 'output' in dev['name'].lower():
                print(f"      Use this to: Capture VoiceMeeter's mixed output")
            elif 'aux' in dev['name'].lower():
                print(f"      Use this to: Capture VoiceMeeter AUX bus")
            else:
                print(f"      Use this to: Capture from VoiceMeeter virtual input")
    
    # Display other devices
    if other_devices:
        print("\n🔊 OTHER INPUT DEVICES:")
        print("-" * 70)
        for dev in other_devices:
            print(f"  [{dev['id']}] {dev['name']}")
            print(f"      Channels: {dev['channels']}, Sample Rate: {dev['sample_rate']} Hz")
    
    print("\n" + "="*70)
    
    return devices, hercules_devices, voicemeeter_devices

def select_device():
    """Helper function to select the audio device with smart defaults"""
    devices, hercules_devices, voicemeeter_devices = list_audio_devices()
    
    print("\n📋 RECOMMENDED ROUTING OPTIONS:")
    print("-" * 70)
    print("1. CAPTURE CONTROLLER EFFECTS (see knobs/faders/effects in real-time):")
    print("   → Your DJ software must output to Hercules controller")
    print("   → Controller processes audio (EQ, filters, effects)")
    print("   → Use VoiceMeeter OR 'Stereo Mix'/'Primary Sound Capture'")
    print("   → Python sees the processed audio with all effects!")
    print()
    print("2. WITH DJ SOFTWARE (Using VoiceMeeter):")
    print("   → DJ software → VoiceMeeter Input")
    print("   → VoiceMeeter → Hercules (A1) + Python (B1)")
    print("   → Captures audio WITH controller effects applied")
    print()
    print("3. DIRECT HARDWARE INPUT (No effects, just raw input):")
    print("   → Select Hercules device directly")
    print("   → Only shows audio coming INTO controller (pre-processing)")
    print("   → Won't show controller knobs/effects changes")
    print("-" * 70)
    
    # Try to auto-detect and suggest
    suggested_id = None
    
    if voicemeeter_devices:
        # Prefer VoiceMeeter Output for routing setups
        for dev in voicemeeter_devices:
            if 'output' in dev['name'].lower():
                suggested_id = dev['id']
                print(f"\n💡 SUGGESTION: Use VoiceMeeter device [{suggested_id}] for DJ software routing")
                break
    
    if suggested_id is None and hercules_devices:
        suggested_id = hercules_devices[0]['id']
        print(f"\n💡 SUGGESTION: Use Hercules device [{suggested_id}] for direct capture")
    
    # User selection
    print()
    user_input = input("Enter device ID (or press Enter for suggestion/default): ").strip()
    
    if user_input == "":
        if suggested_id is not None:
            device_id = suggested_id
            print(f"Using suggested device: [{device_id}]")
        else:
            device_id = None
            print("Using system default device")
    else:
        try:
            device_id = int(user_input)
        except ValueError:
            print("Invalid input, using default device")
            device_id = None
    
    return device_id

def get_optimal_sample_rate(device_id):
    """Get the optimal sample rate for the selected device"""
    if device_id is None:
        return SAMPLE_RATE
    
    device_info = sd.query_devices(device_id)
    device_rate = int(device_info['default_samplerate'])
    
    # Common audio sample rates
    if device_rate in [44100, 48000, 96000]:
        return device_rate
    else:
        print(f"⚠️  Device default rate is {device_rate} Hz, using {SAMPLE_RATE} Hz instead")
        return SAMPLE_RATE

def main():
    """Main function to plot audio stream"""
    
    # Select audio device
    device_id = select_device()
    
    # Get optimal sample rate
    sample_rate = get_optimal_sample_rate(device_id)
    
    if device_id is not None:
        device_name = sd.query_devices(device_id)['name']
        print(f"\n✅ Using device: {device_name}")
        print(f"✅ Sample rate: {sample_rate} Hz")
    else:
        print("\n✅ Using default input device")
        print(f"✅ Sample rate: {sample_rate} Hz")
    
    # Set up the plot
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 9))
    
    device_display = device_name if device_id is not None else "Default Device"
    fig.suptitle(f'Audio Monitor - {device_display}', fontsize=14, fontweight='bold')
    
    # Waveform plot setup
    x_wave = np.arange(0, BLOCK_SIZE) / sample_rate * 1000  # Convert to milliseconds
    line_left, = ax1.plot(x_wave, np.zeros(BLOCK_SIZE), 'b-', label='Left Channel', linewidth=0.7)
    line_right, = ax1.plot(x_wave, np.zeros(BLOCK_SIZE), 'r-', label='Right Channel', linewidth=0.7)
    ax1.set_ylim(-0.01, 0.01)  # Scaled 100x for quiet signals
    ax1.set_xlabel('Time (ms)', fontsize=10)
    ax1.set_ylabel('Amplitude', fontsize=10)
    ax1.set_title('Waveform (Time Domain) - Zoomed 100x for quiet signals', fontsize=11)
    ax1.legend(loc='upper right')
    ax1.grid(True, alpha=0.3)
    
    # Add level indicators
    level_text = ax1.text(0.02, 0.95, '', transform=ax1.transAxes, 
                          verticalalignment='top', fontsize=9,
                          bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    # Spectrum plot setup
    freqs = np.fft.rfftfreq(BLOCK_SIZE, 1/sample_rate)
    spectrum_left, = ax2.plot(freqs, np.zeros(len(freqs)), 'b-', label='Left Channel', linewidth=1)
    spectrum_right, = ax2.plot(freqs, np.zeros(len(freqs)), 'r-', label='Right Channel', linewidth=1)
    ax2.set_xlim(20, 20000)
    ax2.set_ylim(-80, 0)
    ax2.set_xscale('log')
    ax2.set_xlabel('Frequency (Hz)', fontsize=10)
    ax2.set_ylabel('Magnitude (dB)', fontsize=10)
    ax2.set_title('Frequency Spectrum', fontsize=11)
    ax2.legend(loc='upper right')
    ax2.grid(True, alpha=0.3, which='both')
    
    plt.tight_layout()
    
    # Animation update function
    def update(frame):
        try:
            # Get the latest audio data (discard old data)
            data = None
            while not audio_queue.empty():
                data = audio_queue.get_nowait()
            
            if data is not None and data.size > 0:
                # Update waveform
                if data.shape[1] >= 2:  # Stereo
                    left_channel = data[:, 0]
                    right_channel = data[:, 1]
                else:  # Mono
                    left_channel = right_channel = data[:, 0]
                
                line_left.set_ydata(left_channel)
                line_right.set_ydata(right_channel)
                
                # Calculate RMS levels
                rms_left = np.sqrt(np.mean(left_channel**2))
                rms_right = np.sqrt(np.mean(right_channel**2))
                
                # Calculate peak levels
                peak_left = np.max(np.abs(left_channel))
                peak_right = np.max(np.abs(right_channel))
                
                # Update level indicator (as percentage)
                level_text.set_text(f'Levels: L: {rms_left*100:.1f}% (peak: {peak_left*100:.1f}%) | R: {rms_right*100:.1f}% (peak: {peak_right*100:.1f}%)')
                
                # Compute FFT for spectrum
                fft_left = np.fft.rfft(left_channel * signal.windows.hann(len(left_channel)))
                fft_right = np.fft.rfft(right_channel * signal.windows.hann(len(right_channel)))
                
                # Convert to dB scale
                magnitude_left = 20 * np.log10(np.abs(fft_left) + 1e-10)
                magnitude_right = 20 * np.log10(np.abs(fft_right) + 1e-10)
                
                spectrum_left.set_ydata(magnitude_left)
                spectrum_right.set_ydata(magnitude_right)
                
        except queue.Empty:
            pass
        
        return line_left, line_right, spectrum_left, spectrum_right, level_text
    
    # Start the audio stream
    print("\n" + "="*70)
    print("🎵 AUDIO STREAM ACTIVE")
    print("="*70)
    print("➤ Play audio through your selected source")
    print("➤ Watch the waveform and spectrum respond")
    print("➤ Close the plot window to stop")
    print("="*70 + "\n")
    
    try:
        with sd.InputStream(device=device_id, 
                           channels=CHANNELS,
                           samplerate=sample_rate,
                           blocksize=BLOCK_SIZE,
                           callback=audio_callback):
            
            # Start animation
            ani = FuncAnimation(fig, update, interval=UPDATE_INTERVAL, blit=True, cache_frame_data=False)
            plt.show()
    except sd.PortAudioError as e:
        print(f"\n❌ Audio Error: {e}")
        print("\nPossible solutions:")
        print("  • Close other applications using the audio device")
        print("  • Try a different device from the list")
        print("  • Check audio device settings in your OS")
        print("  • Restart the audio device/reconnect USB")
        sys.exit(1)
    
    print("\n✅ Audio stream stopped.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n✅ Stopped by user.")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        print("\nTroubleshooting tips:")
        print("1. Make sure your audio device is connected")
        print("2. Verify the correct device is selected")
        print("3. Check that no other app has exclusive control")
        print("4. Install/update dependencies: pip install sounddevice numpy matplotlib scipy")
        import traceback
        traceback.print_exc()