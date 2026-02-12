"""
Ultra Low Latency DJ Visualizer
144+ FPS
Voicemeeter Out B1
Linear FFT (No dB, No Log)
No Windowing (Raw FFT)
GPU Accelerated (OpenGL)
"""

import sys
import numpy as np
import sounddevice as sd
from PyQt6 import QtWidgets, QtCore
import pyqtgraph as pg

# ==========================
# CONFIG
# ==========================

DEVICE_NAME = "Voicemeeter Out B1"
SAMPLE_RATE = 44100
BLOCK_SIZE = 256         # Lower = lower latency
CHANNELS = 8
FPS = 144

# ==========================
# PRECOMPUTED FFT TOOLS
# ==========================

freqs = np.fft.rfftfreq(BLOCK_SIZE, 1 / SAMPLE_RATE)
time_ms = np.arange(BLOCK_SIZE) / SAMPLE_RATE * 1000  # X-axis in milliseconds

# ==========================
# FAST RING BUFFER
# ==========================

buffer = np.zeros((BLOCK_SIZE, 2), dtype=np.float32)

def audio_callback(indata, frames, time, status):
    if status:
        return
    buffer[:] = indata[:BLOCK_SIZE, :2]

def get_device_id(name):
    for i, dev in enumerate(sd.query_devices()):
        if name.lower() in dev["name"].lower():
            return i
    raise RuntimeError(f"{name} not found")

# ==========================
# QT APPLICATION
# ==========================

app = QtWidgets.QApplication(sys.argv)

# OpenGL ON, no antialias for max speed
pg.setConfigOptions(useOpenGL=True, antialias=False)

win = pg.GraphicsLayoutWidget()
win.setWindowTitle("144 FPS DJ Visualizer")
win.resize(1800, 900)

# Center the window on screen
screen_geometry = app.primaryScreen().availableGeometry()
window_geometry = win.frameGeometry()
center_point = screen_geometry.center()
window_geometry.moveCenter(center_point)
win.move(window_geometry.topLeft())

win.show()

# ==========================
# WAVEFORM PLOT (RAW, FIXED Y-AXIS)
# ==========================

wave_plot = win.addPlot(row=0, col=0)
wave_plot.setYRange(-1.0, 1.0)
wave_plot.setXRange(time_ms[0], time_ms[-1])
wave_plot.showGrid(x=True, y=True)

curve_l = wave_plot.plot(pen=pg.mkPen((0, 255, 255), width=1), name="Left Channel")
curve_r = wave_plot.plot(pen=pg.mkPen((255, 0, 255), width=1), name="Right Channel")

# Horizontal reference line
wave_plot.addLine(y=0, pen=pg.mkPen(200, 200, 200, 100))

wave_plot.setTitle("Waveform (Time Domain)", color="#ffffff", size="12pt")
wave_plot.setLabel('left', 'Amplitude', units='V')
wave_plot.setLabel('bottom', 'Time', units='ms')

# ==========================
# FFT PLOT (LINEAR, NO WINDOW) can apply Hann Window if smoothing is necessary, maybe also convert to dB
# ==========================

spec_plot = win.addPlot(row=1, col=0)
spec_plot.setLogMode(x=False, y=False)
spec_plot.setXRange(0, SAMPLE_RATE // 2)
spec_plot.setYRange(0, 100)
spec_plot.showGrid(x=True, y=True)

curve_spec_l = spec_plot.plot(pen=pg.mkPen((0, 255, 255), width=2), name="Left Channel FFT")
curve_spec_r = spec_plot.plot(pen=pg.mkPen((255, 0, 255), width=2), name="Right Channel FFT")

spec_plot.setTitle("FFT (Linear, No Window)", color="#ffffff", size="12pt")
spec_plot.setLabel('left', 'Magnitude', units='linear')
spec_plot.setLabel('bottom', 'Frequency', units='Hz')

# ==========================
# HIGH-SPEED UPDATE LOOP
# ==========================

def update():
    data = buffer
    left = data[:, 0]
    right = data[:, 1]

    # ---- Waveform ----
    curve_l.setData(time_ms, left)
    curve_r.setData(time_ms, right)

    # ---- FFT without window ----
    fft_l = np.fft.rfft(left)
    fft_r = np.fft.rfft(right)
    curve_spec_l.setData(freqs, np.abs(fft_l))
    curve_spec_r.setData(freqs, np.abs(fft_r))

# ==========================
# 144 FPS TIMER
# ==========================

timer = QtCore.QTimer()
timer.timeout.connect(update)
timer.start(int(1000 / FPS))

# ==========================
# AUDIO STREAM
# ==========================

device_id = get_device_id(DEVICE_NAME)

stream = sd.InputStream(
    device=device_id,
    channels=CHANNELS,
    samplerate=SAMPLE_RATE,
    blocksize=BLOCK_SIZE,
    latency='low',
    callback=audio_callback
)

stream.start()

# ==========================
# RUN
# ==========================

sys.exit(app.exec())
