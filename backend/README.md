# 礼物盒子 MVP

第一版只做一件事：**在浏览器里跟它说话，它用声音回你。**

不做硬件、不做表情、不做记忆。先验证三件事——识别准不准、延迟能不能忍、说话像不像。

## 跑起来

**1. 装依赖**（Python 3.10+）

```bash
pip install -r requirements.txt
```

**2. 拿一个 API Key**

去 https://bailian.console.aliyun.com/ 注册，左侧「API-KEY 管理」新建一个。
新用户每个模型有免费额度，够你测很久。

把 `.env.example` 复制成 `.env`，把 Key 填进去：

```bash
cp .env.example .env
```

**3. 启动**

```bash
python server.py
```

浏览器打开 http://127.0.0.1:8000

点一下圆按钮开始说话，说完再点一下，等它回。

## 它现在是什么

```
浏览器录音(16k WAV)
  → paraformer-realtime-v2   识别成文字
  → qwen-plus                生成回复
  → edge-tts                 合成语音（免费，非克隆）
  → 浏览器播放
```

页面上会显示每一步的耗时，方便你判断瓶颈在哪。

## 你需要验证的

- **识别准不准**：说一句长一点、带口语的话，看转出来的文字对不对。不准就换 `paraformer-v2` 或加热词。
- **延迟**：正常应该在 2–4 秒。超过 6 秒说明哪里串行堵住了。
- **说话像不像**：这是最关键的。`SYSTEM_PROMPT` 里的人设如果不对，回复会很「AI」。直接改 `.env` 里的 `SYSTEM_PROMPT`，改完重启生效。

## 换音色

改 `.env` 里的 `TTS_VOICE`：

| 音色 | 感觉 |
|---|---|
| `zh-CN-YunxiNeural` | 男，年轻，默认 |
| `zh-CN-YunjianNeural` | 男，成熟一点 |
| `zh-CN-XiaoxiaoNeural` | 女，温柔 |

这一版是微软的通用音色，**不是你的声音**。第二步才换成克隆音色。

## 下一步

跑通之后再往下走，顺序别乱：

1. **换克隆音色** —— 录 10 段你的声音，接火山引擎声音复刻或 MiniMax voice_clone，替换 `synthesize()` 一个函数即可
2. **加长期记忆** —— 把对话摘要存 JSON，每次拼进 messages
3. **上硬件** —— ESP32-S3 + INMP441 + MAX98357A + GC9A01 圆屏，服务端代码原样复用

## 文件说明

```
server.py            服务端，三个环节都在这
static/index.html    录音界面，含 16k 重采样和 WAV 编码
tmp/                 临时音频，可以随时删
.env                 你的 Key，别提交到 git
```
