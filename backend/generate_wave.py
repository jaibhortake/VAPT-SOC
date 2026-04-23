import numpy as np
from scipy.io.wavfile import write

# Parameters
samplerate = 48000  # Hz
duration = 30  # seconds
frequency = 1000  # Hz (1 kHz tone)

t = np.linspace(0, duration, int(samplerate * duration), endpoint=False)
audio = 0.5 * np.sin(2 * np.pi * frequency * t)

# Convert to 16-bit PCM
audio_pcm = np.int16(audio * 32767)

write("input.wav", samplerate, audio_pcm)
print("input.wav generated successfully.")