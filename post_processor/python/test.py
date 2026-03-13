import serial
import time
import numpy as np

# --- 配置参数 (请确保与 ESP32 一致) ---
SERIAL_PORT = 'COM3'  
BAUD_RATE = 921600    
# -----------------------------------

def debug_serial():
    try:
        # 打开串口
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"✅ 成功连接到 {SERIAL_PORT}，波特率: {BAUD_RATE}")
        print("开始读取数据... (按 Ctrl+C 停止)\n")
        
        count = 0
        start_time = time.time()

        while True:
            # 检查是否有数据
            if ser.in_waiting > 0:
                # 每次读取一小块，方便实时观察
                raw_data = ser.read(ser.in_waiting)
                
                # 1. 打印原始字节的十六进制格式 (前16个字节)
                #hex_data = raw_data[:16].hex(' ')
                
                # 2. 如果你想看数值（假设是 uint8），取消下面这行注释
                val_data = raw_data[:16]
                decimals = np.frombuffer(raw_data, dtype=np.uint16)
                
                # 3. 统计吞吐量
                count += len(raw_data)
                elapsed = time.time() - start_time
                kb_per_sec = (count / 1024) / elapsed if elapsed > 0 else 0
                
                # 动态刷新显示
                print(f"\r[接收中] 已接收: {count/1024:.1f} KB | 速率: {kb_per_sec:.1f} KB/s | 样本: {decimals[:8]}...", end='')
                
            time.sleep(0.01) # 避免占用 100% CPU

    except serial.SerialException as e:
        print(f"\n❌ 串口错误: {e}")
        print("提示: 请检查串口号是否正确，或是否有其他程序（如串口助手）占用了它。")
    except KeyboardInterrupt:
        print("\n\n🛑 已停止读取。")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()
            print("串口已关闭。")

if __name__ == "__main__":
    debug_serial()