import serial
import time
import numpy as np

# --- 配置 ---
SERIAL_PORT = 'COM3'
BAUD_RATE = 921600
RAW_DATA_FILE = "recording_raw.dat"

def record_to_dat():
    total_bytes = 0
    start_time = time.time()

    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        ser.flushInput()
        
        with open(RAW_DATA_FILE, "w") as f:
            print(f"✅ 正在录制原始数据到 {RAW_DATA_FILE}...")
            print("🛑 停止录音请按: Ctrl+C")
            
            total_bytes = 0      # 总接收字节
            interval_bytes = 0   # 这一秒内接收的字节
            last_check_time = time.time()
            current_rate = 0     # 实时速率 (Bytes/s)
            frequency_dat = 0 # 采样率
            frequency = 0

            leftover = b''         # 上一个一半数据
            pcm_accumulator = b''  # 新增：用于累积解析好的 PCM 字节
            
            while True:
                waiting = ser.in_waiting
                if waiting > 0:
                    raw_chunk = ser.read(waiting)
                    
                    chunk_size = len(raw_chunk)
                    total_bytes += chunk_size
                    interval_bytes += chunk_size

                    raw_data = leftover + raw_chunk
                    start_idx = 0
                    while start_idx < len(raw_data) and (raw_data[start_idx] & 0x01) != 0:  # 抛弃第一位末尾是1的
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
                    # 字节对齐

                    arr = np.frombuffer(valid_data, dtype=np.uint8).reshape(-1, 2)
                    high_bytes = arr[:, 0].astype(np.uint16)
                    low_bytes = arr[:, 1].astype(np.uint16)
                    samples = ((high_bytes >> 2) << 6) | (low_bytes >> 2)

                    np.savetxt(f, samples.astype(np.int16), fmt='%d')

                    frequency_dat += len(samples)

                    # 每隔一秒更新一次实时速率
                    now = time.time()
                    if now - last_check_time >= 1.0:
                        # 计算这一秒的真实速度
                        current_rate = interval_bytes / (now - last_check_time)
                        frequency = frequency_dat / (now - last_check_time)
                        frequency_dat = 0
                        interval_bytes = 0
                        last_check_time = now
                    
                    elapsed = now - start_time
                    # 打印信息：总时长 | 总大小 | 实时每秒字节数
                    print(f"\r[录制中] 时长: {elapsed:.1f}s | 总计: {total_bytes/1024:.1f} KB | 实时速率: {current_rate:.0f} B/s | 采样频率: {frequency:.0f} Hz" , end='')
                
                time.sleep(0.005)

    except KeyboardInterrupt:

        total_time = time.time() - start_time

        with open(RAW_DATA_FILE, "r") as old_f, open("time"+RAW_DATA_FILE, "w") as new_f:
        # 先写头部            
            new_f.write(f"# {total_time}" )
            # 分块读取原文件，避免内存溢出
            for line in old_f:
                new_f.write(line)

        print("\n\n✅ 录制结束。")
        print(f"总时长：{total_time:.1f}s")

    except Exception as e:
        print(f"\n❌ 错误: {e}")
    finally:
        if 'ser' in locals(): ser.close()

if __name__ == "__main__":
    record_to_dat()