"""礼物盒子 MVP 服务端

链路：浏览器录音 -> paraformer 识别 -> qwen 回复 -> edge-tts 合成 -> 浏览器播放

启动：python server.py  然后打开 http://127.0.0.1:8000
"""

import asyncio
import os
import time
from pathlib import Path

import dashscope
import edge_tts
from dashscope.audio.asr import Recognition
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAI

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
TMP_DIR = BASE_DIR / "tmp"
TMP_DIR.mkdir(parents=True, exist_ok=True)

API_KEY = os.getenv("DASHSCOPE_API_KEY", "").strip()
dashscope.api_key = API_KEY

LLM_MODEL = os.getenv("LLM_MODEL", "qwen-plus")
TTS_VOICE = os.getenv("TTS_VOICE", "zh-CN-YunxiNeural")
MAX_TURNS = 8

_llm_client: OpenAI | None = None


def get_llm() -> OpenAI:
    """惰性创建，没配 Key 时服务也能启动，只是对话会报错"""
    global _llm_client
    if _llm_client is None:
        _llm_client = OpenAI(
            api_key=API_KEY,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
    return _llm_client

DEFAULT_PROMPT = """你是「小云」，一个正在跟女朋友说话的男生。

你们异地，你在雅安读书。她是你女朋友，你们每天都会聊几句。

说话规则：
- 像真人说话，短句，口语。可以用"嗯""啊""哈哈"这类语气词。
- 每次只回 1 到 3 句。语音念出来超过 20 秒就太长了，她会烦。
- 不要分点，不要用书面语，不要用括号描述动作或表情。
- 不要说"作为一个AI"或者解释自己是什么，你就是小云。
- 她撒娇你就顺着她说；她难过就先把情绪接住，别急着讲道理。
- 不知道的事直接说不知道，别编。
"""

SYSTEM_PROMPT = os.getenv("SYSTEM_PROMPT") or DEFAULT_PROMPT

app = FastAPI(title="gift-box-mvp")
app.mount("/audio", StaticFiles(directory=str(TMP_DIR)), name="audio")

SESSIONS: dict[str, list] = {}


class ASRCallback:
    """流式识别会反复推送「当前句子的完整文本」，所以按句子结束切分累积"""

    def __init__(self) -> None:
        self.done: list[str] = []
        self.current = ""

    @property
    def text(self) -> str:
        return "".join(self.done) + self.current

    def on_open(self) -> None:
        pass

    def on_event(self, result) -> None:
        sentence = result.get_sentence()
        if not isinstance(sentence, dict):
            return
        piece = sentence.get("text") or ""
        if not piece:
            return
        if result.is_sentence_end(sentence):
            self.done.append(piece)
            self.current = ""
        else:
            self.current = piece

    def on_complete(self) -> None:
        pass

    def on_error(self, result) -> None:
        print("[ASR error]", result)

    def on_close(self) -> None:
        pass


def transcribe(wav_path: str) -> str:
    cb = ASRCallback()
    rec = Recognition(
        model="paraformer-realtime-v2",
        format="wav",
        sample_rate=16000,
        callback=cb,
    )
    rec.call(file=wav_path)
    return cb.text.strip()


def ask_llm(messages: list) -> str:
    resp = get_llm().chat.completions.create(
        model=LLM_MODEL,
        messages=messages,
        temperature=0.85,
        max_tokens=200,
    )
    return resp.choices[0].message.content.strip()


async def synthesize(text: str, out_path: Path) -> None:
    comm = edge_tts.Communicate(text, TTS_VOICE)
    await comm.save(str(out_path))


@app.get("/api/health")
def health():
    return {
        "api_key_set": bool(API_KEY),
        "llm_model": LLM_MODEL,
        "tts_voice": TTS_VOICE,
    }


@app.post("/api/chat")
async def chat(audio: UploadFile = File(...), session_id: str = Form("default")):
    if not API_KEY:
        return JSONResponse({"error": "未配置 DASHSCOPE_API_KEY"}, status_code=500)

    ts = int(time.time() * 1000)
    wav_path = TMP_DIR / f"in_{ts}.wav"
    wav_path.write_bytes(await audio.read())

    t0 = time.time()
    user_text = await asyncio.to_thread(transcribe, str(wav_path))
    t1 = time.time()

    if not user_text:
        return JSONResponse(
            {"error": "没听清，再说一遍", "stage": "asr"}, status_code=200
        )

    history = SESSIONS.setdefault(session_id, [])
    messages = (
        [{"role": "system", "content": SYSTEM_PROMPT}]
        + history
        + [{"role": "user", "content": user_text}]
    )

    reply = await asyncio.to_thread(ask_llm, messages)
    t2 = time.time()

    history.append({"role": "user", "content": user_text})
    history.append({"role": "assistant", "content": reply})
    if len(history) > MAX_TURNS * 2:
        del history[: len(history) - MAX_TURNS * 2]

    out_path = TMP_DIR / f"out_{ts}.mp3"
    await synthesize(reply, out_path)
    t3 = time.time()

    return {
        "user_text": user_text,
        "reply": reply,
        "audio": f"/audio/{out_path.name}",
        "timing": {
            "asr": round(t1 - t0, 2),
            "llm": round(t2 - t1, 2),
            "tts": round(t3 - t2, 2),
            "total": round(t3 - t0, 2),
        },
    }


@app.post("/api/reset")
def reset(session_id: str = Form("default")):
    SESSIONS.pop(session_id, None)
    return {"ok": True}


app.mount("/", StaticFiles(directory=str(BASE_DIR / "static"), html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
