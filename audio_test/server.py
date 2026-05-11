import socket
import wave
import time

HOST = '0.0.0.0'
PORT = 12345
FILE_NAME = "recorded_audio.wav"

def run_server():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen(1)
        print(f"Terminal Server Listening on {PORT}...")
        
        conn, addr = s.accept()
        with conn:
            print(f"Ready for communication with {addr}")
            # Use a file-like object to easily read lines
            f_socket = conn.makefile('rb')
            frames = []

            while True:
                try:
                    line = f_socket.readline().decode('utf-8').strip()
                    if not line: break

                    if line == "START":
                        print("Recording started...", end="", flush=True)
                        frames = []
                        # Read audio in chunks until we hit "STOP"
                        while True:
                            # We check for STOP but we must be careful with binary
                            # For simplicity in this PTT model, we read until the next line is "STOP"
                            # A better way is sending length, but this follows your fix:
                            audio_chunk = conn.recv(1024)
                            if b"STOP" in audio_chunk:
                                # Clean up the chunk to remove the STOP string
                                stop_idx = audio_chunk.find(b"STOP")
                                frames.append(audio_chunk[:stop_idx])
                                break
                            frames.append(audio_chunk)
                            print(".", end="", flush=True)

                        print("\nReceived STOP. Saving file...")
                        with wave.open(FILE_NAME, 'wb') as wf:
                            wf.setnchannels(1)
                            wf.setsampwidth(2)
                            wf.setframerate(16000)
                            wf.writeframes(b''.join(frames))
                        
                        print(f"File Saved. Sending playback...")
                        with open(FILE_NAME, 'rb') as f:
                            f.seek(44)
                            chunk = f.read(1024)
                            while chunk:
                                conn.sendall(chunk)
                                chunk = f.read(1024)
                                time.sleep(0.01)
                        print("Playback Finished. Ready.")

                except Exception as e:
                    print(f"\nError: {e}")
                    break

if __name__ == "__main__":
    run_server()
