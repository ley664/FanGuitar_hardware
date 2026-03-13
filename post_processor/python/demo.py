import serial
import time

# --- 配置参数 ---
SERIAL_PORT = 'COM3'  # Windows上是 COMx，Linux/Mac上是 /dev/ttyUSBx
BAUD_RATE = 921600    # 必须与 ESP32 代码一致
TIMEOUT = 1           # 读取超时时间（秒）

def start_audio_receiver():
    try:
        # 初始化串口
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=TIMEOUT)
        print(f"成功连接到 {SERIAL_PORT}，正在接收 12-bit 音频电平...")
        
        # 清空初始缓冲区，防止读到残余数据
        ser.flushInput()

        while True:
            # 因为 ESP32 发送的是 2 字节一个采样点，所以我们每次读 2 字节
            if ser.in_waiting >= 2:
                raw_data = ser.read(2)
                
                # 字节拼接逻辑：高字节左移 8 位 + 低字节
                # 对应 ESP32 里的：highByte = (rawValue >> 8); lowByte = rawValue & 0xFF;
                value = (raw_data[0] << 8) | raw_data[1]

                # 限制在 12-bit 范围内 (0-4095) 以防万一
                value = value & 0x0FFF

                # --- 简单的可视化：在终端打印电平条 ---
                bar_length = int(value / 80)  # 将 4095 缩放到约 50 个字符宽
                print(f"[{'#' * bar_length}{' ' * (51 - bar_length)}] {value}", end='\r')

    except serial.SerialException as e:
        print(f"串口错误: {e}")
    except KeyboardInterrupt:
        print("\n已停止接收。")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()

if __name__ == "__main__":
    start_audio_receiver()