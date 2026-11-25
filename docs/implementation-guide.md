# 异地陪伴语音盒子实施手册

当前从 **01 按键实物验收** 开始。每个阶段按「准备 → 操作 → 验收」推进。主对话用于执行当前阶段及确认验收。遇到报错或实物现象异常，使用项目里的答疑对话。通过一关后，在进度笔记添加日期和证据。

## 00 环境和裸板

已经验证 Windows、VS Code、ESP-IDF v5.5.6、ESP32-S3、UART 和 Codex。用 VS Code 打开本仓库根目录，选择目标 `esp32s3` 和 ESP-IDF v5.5.6。电脑 USB 接开发板丝印为 COM 的口。设备管理器识别到的开发板端口曾是 COM6，以当前插拔结果为准。

已验收的证据是串口打印 `Hello world!`。从新目录开始时，在 ESP-IDF 终端执行 `idf.py set-target esp32s3` 和 `idf.py build`。环境或串口出问题时优先排查这一步。 [ESP-IDF Windows 入门](https://docs.espressif.com/projects/esp-idf/en/v5.5.6/esp32s3/get-started/)

## 01 按键实物验收

**准备**：四脚轻触按键、两根跳线和万用表。面包板可选，开发板可放桌上。

1. 退出旧串口监视器并拔掉 USB。用万用表通断档找一对松开断开、按下导通的触点。
2. 两个触点分别接 `GPIO14` 和 `GND`。用面包板时，线头和对应触点插在同一孔组。装好后在断电状态复测。当前程序使用内部上拉。
3. 插回 USB，在 VS Code 中确认实际 COM 端口，点 ESP-IDF 的「构建、烧录和监视」。也可在 ESP-IDF 终端运行下方命令。
4. 看见 `Button ready on GPIO14` 后，按下、松开五次。每次应各打印一行 `Button pressed` 和 `Button released`。另做一次长按，确认按住期间只打印一次按下事件。

~~~~powershell
idf.py build
idf.py -p COM6 flash monitor
~~~~

把 COM6 换成拔插识别出的端口。验收时把完整的按下和松开日志记到笔记。 [ESP32-S3 GPIO](https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32s3/api-reference/peripherals/gpio.html)

## 02 功放和喇叭

1. 关闭两路电源后接 MAX98357A。BCLK 接 GPIO15，LRC/WS 接 GPIO16，DIN 接 GPIO17。功放 VIN 用外部 5 V，电源地与开发板 GND 共地。台架上开发板仍由电脑 USB 供电，外部 5 V 正极接功放 VIN。
2. 4 Ω 喇叭的两根线分别接功放 SPK+ 和 SPK−。确认实际模块的 SD/EN 接法。上电前用万用表核对外部 5 V 的电压和极性。
3. 用 ESP-IDF 的标准 I²S TX 驱动建立单独测试。从 16 kHz、16 位、双槽的 Philips I²S 开始，左右槽写入同一段低幅 1 kHz 测试音。打印初始化和写入结果。

**验收**：喇叭能重复发出短音，串口保持运行。无声时先查功放电源、SD/EN、喇叭端子和 DIN。 [MAX98357A 数据手册](https://www.analog.com/media/en/technical-documentation/data-sheets/max98357a-max98357b.pdf) · [ESP-IDF I²S](https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32s3/api-reference/peripherals/i2s.html)

## 03 麦克风和本地录放

1. INMP441 的 VDD 接 3V3，GND 接 GND，SCK、WS、SD 分别接 GPIO4、GPIO5、GPIO6。L/R 接 GND，选择左槽。
2. 建立 I²S RX 测试。用 16 kHz、每槽 32 位的双槽标准 I²S 配置，读取左槽数据，提取带符号采样。每 200 ms 打印峰值或 RMS，分别测安静和靠近说话。
3. 转成 16 位单声道 PCM，先录固定三秒并用上一关的功放播放。三秒样本约 96 KB，大缓冲分配在堆或经确认启用的 PSRAM。听清后才把 GPIO14 改成按住录音、松开结束。
4. 播放时暂停采集。加入录音时长上限及错误后回到待机的行为。

**验收**：说话时读数变化，回放能辨认一句话。记下音量、采样格式和异常现象。 [INMP441 数据手册](https://invensense.tdk.com/wp-content/uploads/2015/02/INMP441.pdf)

## 04 Wi-Fi 和固定音频

1. 让 ESP32-S3 连 2.4 GHz Wi-Fi，串口记录连接结果和局域网 IP。Wi-Fi 凭据保存在本地配置。
2. 电脑放一份 16 kHz、16 位、单声道 PCM WAV，先用同一局域网的手机访问电脑测试地址。再让 ESP32 发 GET 下载并播放。解析 WAV 时查找 `fmt ` 和 `data` 块。
3. 在本地测试服务实现 `POST /api/device/echo`。输入和返回都使用 `audio/wav`，设置长度限制和超时。让设备录三秒、上传并播放返回的音频。

**验收**：既能播放固定 WAV，也能回放自己上传的录音。电脑测试服务只在私有局域网使用。

## 05 浏览器原型和 AI 对话

1. 进入 `backend` 目录，使用带 pip 的 CPython 建虚拟环境并按 `requirements.txt` 安装依赖。从 `.env.example` 创建本地 `.env`，填写自己的百炼密钥。
2. 启动 `server.py` 后访问 `http://127.0.0.1:8000`。先在网页录一句话，分别核对转写、模型回复和通用音色。
3. 新增设备专用 `POST /api/device/chat`，沿用回环关的 WAV 规格。服务器将识别、模型和合成串起来，在服务端将输出统一转成 WAV，固件复用上一步的播放逻辑。
4. 连做三轮，记录松手到出声时间。通用音色稳定后，再把服务端 TTS 换成用户本人的火山复刻音色。

**验收**：盒子能对答，超时能提示并回待机。网页现有 `/api/chat` 使用自己的响应格式，设备接口另行实现。

## 06 圆屏、触摸和灯环

1. 先用 GC9A01 跑纯色测试。SCK、MOSI、CS、DC、RST 对应 GPIO12、11、10、9、8。供电和 GPIO7 背光控制以实物模组资料为准。
2. 若实物确有 CST816S 触摸，先扫描其 I²C。预留 SDA、SCL、INT 为 GPIO41、42、40。触摸复位和排线脚序按实物确认。之后让触摸复用按键的触发事件。
3. 圆屏先实现待机、录音、等待、播放四个状态。最后接灯环，数据 GPIO21 经电平转换至 DIN，灯环用独立的 5 V 支路并共地。第一次点亮从低亮度开始。

**验收**：显示状态跟语音交互一致，触摸和按键都能触发，灯环和喇叭一起工作时开发板保持稳定。 [同类圆屏和触摸接口](https://www.waveshare.com/wiki/1.28inch_Touch_LCD) · [灯环供电和信号](https://learn.adafruit.com/adafruit-neopixel-uberguide/best-practices/)

## 07 手机异地留言

1. 做可登录的手机上传页。后端给真人语音分配留言 ID，保存设备 ID、时间和状态。
2. 设备空闲时向 HTTPS 服务查询未读留言。界面提示新留言，用户触发后播放原始录音，播放完再确认。
3. 为手机和设备使用各自的鉴权，设备验证服务器 TLS 证书。手机用蜂窝网络、盒子用家中 Wi-Fi 完成跨网络测试。

**验收**：正确收到并播出真人留言。分别验证盒子断网重新上线、重复请求和掉电恢复。

## 08 装壳和交付

1. 在工作台验证每个模块，再固定到洞洞板或壳体。保留 USB 接口、麦克风孔、喇叭孔、按键和可拆盖。按实物资料安排单电源入口。
2. 检查接头、绝缘和固定。做音频加灯效、连续对话、重启恢复和手机留言测试。
3. 更新进度笔记，登记已实测的硬件和固件版本。Git 远程地址在账号授权并确认目标后登记，推送之前核对忽略项和变更。

**验收**：开机可恢复、按键能对话、手机可发留言、常用音量和灯效下运行稳定。
