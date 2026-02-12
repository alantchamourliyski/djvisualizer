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
SAMPLE_RATE = 44100  # Hercules controllers typically use 48.1kHz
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