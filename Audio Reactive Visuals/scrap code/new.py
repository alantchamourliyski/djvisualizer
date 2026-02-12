"""
Minimal Real-Time Audio Visualizer
Device: Voicemeeter Out B1 (VB-Audio)
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import sounddevice as sd
from scipy.signal import windows
import queue

# ==============================
# Configuration (Fixed for B1)
# ==============================

DEVICE_NAME = "Voicemeeter Out B1"
SAMPLE_RATE = 44100
BLOCK_SIZE = 1024
CHANNELS = 2          # We only use first 2 channels of the 8 available
UPDATE_INTERVAL = 1  # ms

audio_queue = queue.Queue()


# ==============================
# Audio Callback
# ==============================

def audio_callback(indata, frames, time, status):
    if status:
        print(status)
    audio_queue.put(indata[:, :2].copy())  # Only first 2 channels


# ==============================
# Find Voicemeeter B1 Device
# ==============================

def get_device_id(name):
    devices = sd.query_devices()
    for i, dev in enumerate(devices):
        if name.lower() in dev["name"].lower():
            return i
    raise RuntimeError(f"{name} not found. Check device name.")


# ==============================
# Main
# ==============================

def main():

    device_id = get_device_id(DEVICE_NAME)
    print(f"Using device: {sd.query_devices(device_id)['name']}")

    # -------- Plot Setup --------
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))
    fig.suptitle("Voicemeeter B1 Audio Monitor", fontsize=14)

    # Time axis (ms)
    x_time = np.arange(BLOCK_SIZE) / SAMPLE_RATE * 1000

    # Waveform
    line_l, = ax1.plot(x_time, np.zeros(BLOCK_SIZE))
    line_r, = ax1.plot(x_time, np.zeros(BLOCK_SIZE))
    ax1.set_ylim(-1, 1)
    ax1.set_xlabel("Time (ms)")
    ax1.set_ylabel("Amplitude")
    ax1.set_title("Waveform")
    ax1.grid(True)

    # Frequency axis
    freqs = np.fft.rfftfreq(BLOCK_SIZE, 1 / SAMPLE_RATE)
    spec_l, = ax2.plot(freqs, np.zeros(len(freqs)))
    spec_r, = ax2.plot(freqs, np.zeros(len(freqs)))
    ax2.set_xlim(20, 20000)
    ax2.set_ylim(0, 60)
    ax2.set_xlabel("Frequency (Hz)")
    ax2.set_ylabel("Magnitude (dB)")
    ax2.set_title("Spectrum")
    ax2.grid(True)

    plt.tight_layout()

    # -------- Update Function --------
    def update(frame):
        while not audio_queue.empty():
            data = audio_queue.get_nowait()

        if 'data' in locals():
            left = data[:, 0]
            right = data[:, 1]

            # Update waveform
            line_l.set_ydata(left)
            line_r.set_ydata(right)

            # FFT
            window = windows.hann(len(left))
            fft_l = np.fft.rfft(left * window)
            fft_r = np.fft.rfft(right * window)

            mag_l = 20 * np.log10(np.abs(fft_l) + 1e-10)
            mag_r = 20 * np.log10(np.abs(fft_r) + 1e-10)

            spec_l.set_ydata(mag_l)
            spec_r.set_ydata(mag_r)

        return line_l, line_r, spec_l, spec_r

    # -------- Start Stream --------
    with sd.InputStream(
        device=device_id,
        channels=8,              # B1 provides 8 channels
        samplerate=SAMPLE_RATE,
        blocksize=BLOCK_SIZE,
        callback=audio_callback
    ):
        ani = FuncAnimation(fig, update, interval=UPDATE_INTERVAL, blit=True)
        plt.show()


if __name__ == "__main__":
    main()
