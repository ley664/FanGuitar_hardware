import serial
import numpy as np
import pyaudio
import queue
import threading

# --- 参数配置 ---
SERIAL_PORT = 'COM3'      # 你的 ESP32 端口
BAUD_RATE = 921600
SAMPLE_RATE = 44100       # 必须与 ESP32 的 I2S 配置严格一致
CHUNK_SIZE = 1024         # 每次交给声卡的采样点数

# 线程安全队列，用于存放解析后的 PCM 数据
audio_queue = queue.Queue(maxsize=100)

# --- 修改后的 serial_reader 部分 ---

def serial_reader():
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
        ser.flushInput()
        print(f"✅ 已连接 {SERIAL_PORT}，开始实时监听...")
        
        leftover = b'' 
        pcm_accumulator = b''  # 新增：用于累积解析好的 PCM 字节
        
        # 计算每个数据块需要的字节数 (16位单声道，所以采样点 * 2)
        REQUIRED_BYTES = CHUNK_SIZE * 2

        while True:
            if ser.in_waiting > 0:
                raw_data = leftover + ser.read(ser.in_waiting)
                
                # --- 协议对齐逻辑 (保持不变) ---
                start_idx = 0
                while start_idx < len(raw_data) and (raw_data[start_idx] & 0x01) != 0:
                    start_idx += 1
                valid_data = raw_data[start_idx:]
                if len(valid_data) < 2:
                    leftover = valid_data
                    continue
                if len(valid_data) % 2 != 0:
                    leftover = valid_data[-1:]
                    valid_data = valid_data[:-1]
                else:
                    leftover = b''

                # --- 解析逻辑 ---
                arr = np.frombuffer(valid_data, dtype=np.uint8).reshape(-1, 2)
                high_bytes = arr[:, 0].astype(np.uint16)
                low_bytes = arr[:, 1].astype(np.uint16)
                samples = ((high_bytes >> 2) << 6) | (low_bytes >> 2)
                samples = (samples.astype(np.float32) - 2048) * 15
                pcm_data = np.clip(samples, -32768, 32767).astype(np.int16).tobytes()

                # --- 关键修改：按 CHUNK_SIZE 切分 ---
                pcm_accumulator += pcm_data
                
                # 只有当累积的数据足够一个 CHUNK 时，才塞进队列
                while len(pcm_accumulator) >= REQUIRED_BYTES:
                    chunk = pcm_accumulator[:REQUIRED_BYTES]
                    pcm_accumulator = pcm_accumulator[REQUIRED_BYTES:]
                    
                    if not audio_queue.full():
                        audio_queue.put(chunk)
                
    except Exception as e:
        print(f"❌ 错误: {e}")

def audio_callback(in_data, frame_count, time_info, status):
    """PyAudio 音频输出回调函数"""
    try:
        # get_nowait 保证回调函数不阻塞，音频驱动最怕阻塞
        data = audio_queue.get_nowait()
        return (data, pyaudio.paContinue)
    except queue.Empty:
        # 如果队列空了，返回静音，防止咔哒声
        return (np.zeros(frame_count, dtype=np.int16).tobytes(), pyaudio.paContinue)

# --- 主程序 ---
p = pyaudio.PyAudio()

# 打开音频流
stream = p.open(format=pyaudio.paInt16,
                channels=1,
                rate=SAMPLE_RATE,
                output=True,
                frames_per_buffer=CHUNK_SIZE,
                stream_callback=audio_callback)

# 启动串口接收线程
t = threading.Thread(target=serial_reader, daemon=True)
t.start()

print("🎧 监听中... 按 Ctrl+C 停止")
stream.start_stream()

try:
    while stream.is_active():
        pass
except KeyboardInterrupt:
    print("\n🛑 停止播放")
    stream.stop_stream()
    stream.close()
    p.terminate()