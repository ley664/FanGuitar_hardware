import serial
import pyaudio
import numpy as np
import sys

# --- 配置 ---
SERIAL_PORT = 'COM3'
BAUD_RATE = 921600
SAMPLE_RATE = 44100  # 需与 ESP32 发送频率匹配
CHUNK = 2048          # 减小缓冲区可以降低延迟，但会增加 CPU 压力

# 初始化串口
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE)
    ser.flushInput()
except Exception as e:
    print(f"无法打开串口: {e}")
    sys.exit()

# 初始化 PyAudio
p = pyaudio.PyAudio()
stream = p.open(format=pyaudio.paInt16,
                channels=1,
                rate=SAMPLE_RATE,
                output=True,
                frames_per_buffer=CHUNK)

print(f"开始接收并播放音频...")
print("采样值  |  可视化波形")

try:
    while True:
        # 每次读取一个 CHUNK 的数据 (每个采样点 2 字节)
        if ser.in_waiting >= CHUNK * 2:
            raw_bytes = ser.read(CHUNK * 2)
            
            # 将二进制转为 16位整数 (大端序 '>i2')
            samples = np.frombuffer(raw_bytes, dtype='>i2')
            
            # 清理 12-bit 数据位并放大音量 (12位 -> 16位)
            # 确保只取低 12 位，避免标志位干扰
            clean_samples = (samples & 0x0FFF) << 3
            
            # --- 打印数据部分 ---
            # 为了不卡顿，我们每处理一个 CHUNK 只打印该块的第一个值和简易波形
            current_val = samples[0] & 0x0FFF
            bar = '#' * (current_val // 128) # 缩小比例显示
            print(f"{current_val:4d} | {bar:<32}", end='\r')
            
            # 写入声卡播放
            stream.write(clean_samples.tobytes())

except KeyboardInterrupt:
    print("\n用户终止")
finally:
    stream.stop_stream()
    stream.close()
    p.terminate()
    ser.close()