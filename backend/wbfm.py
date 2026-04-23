# wbfm.py
import numpy as np
import wave
import sys

def wav_to_iq(wav_file, iq_file):
    with wave.open(wav_file, 'rb') as wf:
        num_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        num_frames = wf.getnframes()

        if sampwidth != 2:
            raise ValueError("Only 16-bit PCM WAV files are supported.")

        audio_data = wf.readframes(num_frames)
        audio_samples = np.frombuffer(audio_data, dtype=np.int16)

        if num_channels == 2:
            audio_samples = audio_samples[::2]  # convert to mono

        # Normalize and FM modulate
        audio_norm = audio_samples / 32768.0
        k = 2.0 * np.pi * 75e3 / framerate  # modulation index
        phase = np.cumsum(k * audio_norm)
        iq = np.exp(1j * phase)

        # Interleave real and imaginary parts for HackRF
        iq_interleaved = np.empty(iq.size * 2, dtype=np.uint8)
        iq_interleaved[0::2] = np.clip((np.real(iq) * 127.5 + 127.5), 0, 255).astype(np.uint8)
        iq_interleaved[1::2] = np.clip((np.imag(iq) * 127.5 + 127.5), 0, 255).astype(np.uint8)

        with open(iq_file, 'wb') as f:
            f.write(iq_interleaved.tobytes())

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 wbfm.py input.wav output.iq")
        sys.exit(1)

    wav_to_iq(sys.argv[1], sys.argv[2])
    print(f"Converted {sys.argv[1]} to IQ data at {sys.argv[2]}")
