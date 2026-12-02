from TTS.api import TTS

def say(text, ref_wav, out_wav):
    t = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to("cuda")
    t.tts_to_file(text=text, speaker_wav=ref_wav, language="en", file_path=out_wav)
    return out_wav
