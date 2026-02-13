"""
visualizer.py - Audio Visualizer
Loads audio configuration and displays waveform and spectrum
"""

import sys
import json
import numpy as np
import sounddevice as sd
from pathlib import Path
from PyQt6 import QtWidgets, QtCore
import pyqtgraph as pg

# Load configuration
CONFIG_FILE = Path.home() / "Desktop" / "Python Programs" / "djvisualizer" / "Audio Reactive Visuals" / "audio_config.json"

try:
    with open(CONFIG_FILE, 'r') as f:
        config = json.load(f)
    DEVICE_ID = config['device_id']
    SAMPLE_RATE = config['sample_rate']
    print(f"Loaded config: Device [{DEVICE_ID}] {config['device_name']}")
except FileNotFoundError:
    print("No configuration found. Run setup.py first.")
    sys.exit(1)

# Audio settings
BLOCK_SIZE = 256
CHANNELS = 2
FPS = 144

# Precompute
freqs = np.fft.rfftfreq(BLOCK_SIZE, 1 / SAMPLE_RATE)
time_ms = np.arange(BLOCK_SIZE) / SAMPLE_RATE * 1000

# Audio buffer
buffer = np.zeros((BLOCK_SIZE, 2), dtype=np.float32)

def audio_callback(indata, frames, time, status):
    """Audio input callback"""
    if status:
        print(status)
    buffer[:] = indata[:BLOCK_SIZE, :2]

# Qt Application
app = QtWidgets.QApplication(sys.argv)
pg.setConfigOptions(useOpenGL=True, antialias=False)

# Window
win = pg.GraphicsLayoutWidget()
win.setWindowTitle(f"DJ Visualizer - {config['device_name']}")
win.resize(1800, 900)
win.show()

# Waveform plot
wave_plot = win.addPlot(row=0, col=0)
wave_plot.setYRange(-1.0, 1.0)
wave_plot.setXRange(time_ms[0], time_ms[-1])
wave_plot.showGrid(x=True, y=True)
wave_plot.setTitle("Waveform", size="12pt")
wave_plot.setLabel('left', 'Amplitude')
wave_plot.setLabel('bottom', 'Time (ms)')

curve_l = wave_plot.plot(pen=pg.mkPen((0, 255, 255), width=1))
curve_r = wave_plot.plot(pen=pg.mkPen((255, 0, 255), width=1))

# Spectrum plot
spec_plot = win.addPlot(row=1, col=0)
spec_plot.setLogMode(x=False, y=False)
spec_plot.setXRange(0, SAMPLE_RATE // 2)
spec_plot.setYRange(0, 100)
spec_plot.showGrid(x=True, y=True)
spec_plot.setTitle("FFT Spectrum", size="12pt")
spec_plot.setLabel('left', 'Magnitude')
spec_plot.setLabel('bottom', 'Frequency (Hz)')

curve_spec_l = spec_plot.plot(pen=pg.mkPen((0, 255, 255), width=2))
curve_spec_r = spec_plot.plot(pen=pg.mkPen((255, 0, 255), width=2))

# Update function
def update():
    """Update visualization"""
    left = buffer[:, 0]
    right = buffer[:, 1]
    
    # Update waveform
    curve_l.setData(time_ms, left)
    curve_r.setData(time_ms, right)
    
    # Update FFT
    fft_l = np.fft.rfft(left)
    fft_r = np.fft.rfft(right)
    curve_spec_l.setData(freqs, np.abs(fft_l))
    curve_spec_r.setData(freqs, np.abs(fft_r))

# Timer
timer = QtCore.QTimer()
timer.timeout.connect(update)
timer.start(int(1000 / FPS))

# Audio stream
print(f"Starting audio stream at {SAMPLE_RATE} Hz...")

stream = sd.InputStream(
    device=DEVICE_ID,
    channels=CHANNELS,
    samplerate=SAMPLE_RATE,
    blocksize=BLOCK_SIZE,
    latency='low',
    callback=audio_callback
)

stream.start()
print("Audio stream started. Close window to exit.")

# Run
sys.exit(app.exec())