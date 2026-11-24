# ESP32-S3 异地 AI 语音陪伴盒

固件使用 C 和 ESP-IDF v5.5.6。当前实现了 GPIO14 实体按键输入、内部上拉和 30 ms 消抖。backend 目录包含已有的 Python/FastAPI 语音原型。固件和服务端目前各自运行。

## 固件

在 VS Code 打开本仓库根目录，使用 Espressif ESP-IDF 扩展选择 v5.5.6。在 ESP-IDF 终端运行以下命令构建固件：

    idf.py set-target esp32s3
    idf.py build

断电后将按键的两个触点分别接到开发板的 GPIO14 和 GND。使用 USB 数据线接开发板的 COM 口，在 VS Code 选实际识别到的串口，使用 UART 烧录并打开监视器。串口会显示 Button ready on GPIO14，按下和松开分别显示 Button pressed 和 Button released。

## 本机语音原型

在 PowerShell 进入 backend 目录，创建虚拟环境并安装依赖：

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

第一次启动时，将 .env.example 复制为 .env，填写自己的 DASHSCOPE_API_KEY。然后启动服务：

    .\.venv\Scripts\python.exe server.py

在浏览器打开 http://127.0.0.1:8000。服务绑定回环地址供本机测试。试录音频和合成语音保存在 backend/tmp，API 密钥保存在本地 .env。

## 后续验证

依次验证 I²S 功放和喇叭、I²S 麦克风、Wi-Fi 传输，再连接本机语音原型。
