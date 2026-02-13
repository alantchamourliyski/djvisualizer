"""
visualizer_opengl.py - PyQt6 OpenGL Visualizer
Flashy GPU-accelerated visuals with proper buffer management
"""

import sys
import json
import numpy as np
import sounddevice as sd
from pathlib import Path
from PyQt6 import QtWidgets, QtCore
from PyQt6.QtOpenGLWidgets import QOpenGLWidget
from OpenGL.GL import *
from OpenGL.GLU import *
import colorsys
from collections import deque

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

# Audio settings - larger buffer to prevent overflow
BLOCK_SIZE = 256        # Larger to prevent overflow
CHANNELS = 2
FPS = 144              # Reasonable FPS

# Audio buffers with overflow protection
audio_queue = deque(maxlen=10)  # Queue to handle overflow
current_buffer = np.zeros((BLOCK_SIZE, 2), dtype=np.float32)
fft_history = np.zeros((50, BLOCK_SIZE // 2 + 1))

# Energy values
bass_energy = 0.0
mid_energy = 0.0
high_energy = 0.0

def audio_callback(indata, frames, time, status):
    """Audio callback with overflow protection"""
    if status:
        # Silently handle overflow - don't spam console
        pass
    
    # Add to queue instead of direct assignment
    audio_queue.append(indata[:BLOCK_SIZE, :2].copy())

def process_audio():
    """Process audio from queue"""
    global current_buffer, bass_energy, mid_energy, high_energy
    
    # Get latest audio if available
    if audio_queue:
        current_buffer = audio_queue.pop()
        # Clear old data
        audio_queue.clear()
    
    # Calculate energies
    mono = (current_buffer[:, 0] + current_buffer[:, 1]) / 2
    fft = np.abs(np.fft.rfft(mono))
    
    # Update history
    fft_history[1:] = fft_history[:-1]
    fft_history[0] = fft
    
    # Frequency bands (smoother)
    bass_energy = np.mean(fft[0:5]) * 5.0
    mid_energy = np.mean(fft[5:20]) * 2.5
    high_energy = np.mean(fft[20:]) * 1.0


class OpenGLVisualizer(QOpenGLWidget):
    """OpenGL widget for flashy audio-reactive visuals"""
    
    def __init__(self):
        super().__init__()
        self.rotation_x = 0.0
        self.rotation_y = 0.0
        self.hue = 0.0
        
    def initializeGL(self):
        """Initialize OpenGL context"""
        glClearColor(0.0, 0.0, 0.05, 1.0)  # Dark blue background
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_LINE_SMOOTH)
        glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)
        
    def resizeGL(self, w, h):
        """Handle window resize"""
        glViewport(0, 0, w, h)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45, w / h if h != 0 else 1, 0.1, 50.0)
        glMatrixMode(GL_MODELVIEW)
        
    def paintGL(self):
        """Render frame"""
        # Process audio
        process_audio()
        
        # Update animation values (slower, smoother)
        self.rotation_x += bass_energy * 0.1
        self.rotation_y += mid_energy * 0.05
        self.hue = (self.hue + 0.001) % 1.0
        
        # Get color
        r, g, b = colorsys.hsv_to_rgb(self.hue, 0.8, 1.0)
        
        # Clear
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        
        # Position camera
        glTranslatef(0.0, 0.0, -10.0)
        
        # Gentle rotation
        glRotatef(self.rotation_x * 0.5, 1, 0, 0)
        glRotatef(self.rotation_y * 0.5, 0, 1, 0)
        
        # Draw visuals
        self.draw_waveform_circle(r, g, b)
        
        glPushMatrix()
        glTranslatef(0, -2, 0)
        self.draw_frequency_bars(r, g, b)
        glPopMatrix()
        
        self.draw_bass_pulse(r, g, b)
        self.draw_particles(r, g, b)
        
    def draw_waveform_circle(self, r, g, b):
        """Draw circular waveform"""
        waveform = current_buffer[:, 0]
        num_points = len(waveform)
        
        glLineWidth(2.0)
        glBegin(GL_LINE_LOOP)
        for i in range(num_points):
            angle = (i / num_points) * 2 * np.pi
            radius = 2.0 + waveform[i] * 1.5
            
            x = np.cos(angle) * radius
            y = np.sin(angle) * radius
            
            # Color gradient
            color_shift = (i / num_points)
            glColor4f(r * (1 - color_shift) + color_shift, g, b, 0.8)
            glVertex3f(x, y, 0)
        glEnd()
    
    def draw_frequency_bars(self, r, g, b):
        """Draw spectrum bars"""
        fft = np.abs(np.fft.rfft(current_buffer[:, 0]))
        num_bars = min(32, len(fft))
        
        glBegin(GL_QUADS)
        for i in range(num_bars):
            height = min(fft[i] * 3.0, 5.0)  # Cap height
            x = (i / num_bars) * 8 - 4
            width = 0.2
            
            # Color based on frequency
            bar_hue = (self.hue + i / num_bars) % 1.0
            bar_r, bar_g, bar_b = colorsys.hsv_to_rgb(bar_hue, 0.8, 1.0)
            
            glColor4f(bar_r, bar_g, bar_b, 0.7)
            
            # Draw bar
            glVertex3f(x - width/2, 0, 0)
            glVertex3f(x + width/2, 0, 0)
            glVertex3f(x + width/2, height, 0)
            glVertex3f(x - width/2, height, 0)
        glEnd()
    
    def draw_bass_pulse(self, r, g, b):
        """Draw pulsing circle for bass"""
        segments = 32
        radius = 1.0 + bass_energy * 0.5
        
        glLineWidth(3.0)
        glBegin(GL_LINE_LOOP)
        for i in range(segments):
            angle = (i / segments) * 2 * np.pi
            x = np.cos(angle) * radius
            y = np.sin(angle) * radius
            
            glColor4f(r, g, b, 0.6)
            glVertex3f(x, y, -2)
        glEnd()
    
    def draw_particles(self, r, g, b):
        """Draw particle trails"""
        glPointSize(2.0)
        glBegin(GL_POINTS)
        
        for i in range(0, len(fft_history), 3):
            for j in range(0, len(fft_history[i]), 8):
                magnitude = fft_history[i][j]
                
                if magnitude > 0.2:
                    x = (j / len(fft_history[i])) * 6 - 3
                    y = (i / len(fft_history)) * 3 - 1.5
                    z = -3
                    
                    alpha = 1.0 - (i / len(fft_history))
                    glColor4f(r, g, b, alpha * 0.4)
                    glVertex3f(x, y, z)
        
        glEnd()


# Qt Application
app = QtWidgets.QApplication(sys.argv)

# Main window
window = QtWidgets.QMainWindow()
window.setWindowTitle(f"OpenGL Visualizer - {config['device_name']}")
window.setGeometry(100, 100, 1920, 1080)

# OpenGL widget
gl_widget = OpenGLVisualizer()
window.setCentralWidget(gl_widget)
window.show()

# Update timer
timer = QtCore.QTimer()
timer.timeout.connect(gl_widget.update)
timer.start(int(1000 / FPS))

# Start audio stream
print(f"Starting audio stream...")
print(f"  Sample Rate: {SAMPLE_RATE} Hz")
print(f"  Block Size: {BLOCK_SIZE}")
print(f"  FPS: {FPS}")

stream = sd.InputStream(
    device=DEVICE_ID,
    channels=CHANNELS,
    samplerate=SAMPLE_RATE,
    blocksize=BLOCK_SIZE,
    callback=audio_callback
)

stream.start()
print("Audio stream started! 🎵")
print("Close window to exit")

# Run
sys.exit(app.exec())