"""
Future voice I/O channel.

Integration point for STT/TTS. Candidates:
  - Vosk (offline STT)
  - Whisper.cpp (offline STT)
  - Piper (offline TTS)

class VoiceChannel:
    def __init__(self, stt_engine, tts_engine):
        self.stt = stt_engine
        self.tts = tts_engine

    async def receive(self) -> str | None:
        audio = await self.stt.listen()
        return await self.stt.transcribe(audio)

    async def send(self, message: str) -> None:
        await self.tts.speak(message)
        print(f"[Voice] {message}")
"""
