import numpy as np
import wave

# --- 配置 ---
INPUT_FILE = "recording_raw.dat"
OUTPUT_WAV = "output_audio.wav"
SAMPLE_RATE = 44100  # 与 ESP32 设置保持一致

def process_dat_to_wav():
    print(f"📦 正在读取 {INPUT_FILE}...")
    with open(INPUT_FILE, "rb") as f:
        raw_bytes = np.frombuffer(f.read(), dtype=np.uint8)

    print("🔍 正在同步并解析协议...")
    
    # 1. 寻找对齐：找到第一个标志位为 0 的字节作为高位起点
    # 标志位在最后一位：(byte & 0x03) 或者你协议里用的位
    # 根据你的代码：high = (val >> 6) << 2 | 0; low = (val & 0x3F) << 2 | 1
    # 所以判断最后一位（bit 0）即可
    
    start_idx = 0
    while start_idx < len(raw_bytes) and (raw_bytes[start_idx] & 0x01) != 0:
        start_idx += 1
    
    # 2. 截取成对的数据
    valid_len = ((len(raw_bytes) - start_idx) // 2) * 2
    raw_paired = raw_bytes[start_idx : start_idx + valid_len].reshape(-1, 2)
    
    # 3. 提取高位和低位
    high_bytes = raw_paired[:, 0].astype(np.uint16)
    low_bytes = raw_paired[:, 1].astype(np.uint16)
    
    # 4. 还原 12-bit 数据
    # 逻辑：((high >> 2) << 6) | (low >> 2)
    samples = ((high_bytes >> 2) << 6) | (low_bytes >> 2)
    
    # 5. 归一化处理
    # ESP32 ADC 是 0-4095，我们需要将其映射到 Wav 的 Int16 范围 (-32768 to 32767)
    # 先减去中位值（去除直流偏移），再放大
    samples = (samples.astype(np.float32) - 2048) * 15 
    samples = np.clip(samples, -32768, 32767).astype(np.int16)

    print(f"🎸 解析完成，得到 {len(samples)} 个采样点")

    # 6. 写入 WAV 文件
    with wave.open(OUTPUT_WAV, 'wb') as wf:
        wf.setnchannels(1)           # 单声道
        wf.setsampwidth(2)          # 16-bit (2 bytes)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(samples.tobytes())
    
    print(f"✅ 已生成: {OUTPUT_WAV}")

if __name__ == "__main__":
    process_dat_to_wav()