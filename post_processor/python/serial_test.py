import threading
import serial
import time
import queue
import numpy as np
import pyaudio

# --- 配置参数 ---
SERIAL_PORT = 'COM3'  # 串口号
BAUD_RATE = 921600    # 与代码一致
TIMEOUT = 0.1         # 超过时间（秒）
SAMPLE_RATE = 44100   # 采样频率

# --- 缓存设计 ---
CHUNK_SIZE = 4800
Buffer = np.zeros(CHUNK_SIZE*2, dtype=np.int16)
Buffer_0 = Buffer[0:CHUNK_SIZE]
Buffer_1 = Buffer[CHUNK_SIZE:2*CHUNK_SIZE]

# --- 标志位 ---
_Flag_ReadyBuf:int = 0  # 目前哪个内存块的存满的可以发送
_Flag_Changeable:int = 0    # 注1表示填充完毕可以发送 
p = pyaudio.PyAudio()


def start_audio_receiver():
    global _Flag_ReadyBuf,_Flag_Changeable

    try:
        # 打开串口
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=TIMEOUT)
        print(f"成功连接到 {SERIAL_PORT}，波特率: {BAUD_RATE}")
        print("开始读取数据... (按 Ctrl+C 停止)\n")

        ser.flushInput()   # 清空数据

        while ser.in_waiting < 200: #预存200字节
            pass 

        idx = 0   # 记录存储地址

        print(_Flag_Changeable)

        while True:
            if ser.in_waiting >= 2:
                raw_data = ser.read(2)
                
                if raw_data[0] & 1 : # 如果最后一位是1 证明读到的是上一个的低位
                    raw_data[0] = raw_data[1]
                    raw_data[1] = ser.read(1)
                    

                data_new = ( raw_data[0] >> 2 ) << 6 | ( ( raw_data[1] >>2 ) & 0x03F)
                data_new = data_new & 0x0FFF

                while _Flag_Changeable == 1:    # 等待发送完毕
                    pass

                if idx < CHUNK_SIZE :
                    Buffer[(1-_Flag_ReadyBuf)*CHUNK_SIZE+idx] = data_new
                    idx += 1
                    print(idx)
                else:
                    idx = 0
                    _Flag_ReadyBuf = 1 - _Flag_ReadyBuf
                    _Flag_Changeable = 1
                    
    except serial.SerialException as e:
        print(f"串口错误: {e}")
    except KeyboardInterrupt:
        print("\n已停止接收。")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()

def callback(in_data, frame_count, time_info, status):
    global _Flag_ReadyBuf,_Flag_Changeable

    while _Flag_Changeable == 0:
        pass

    print(_Flag_ReadyBuf)
    if _Flag_ReadyBuf == 1 :
        now_buff = Buffer_1
    else:
        now_buff = Buffer_0

    _Flag_Changeable = 0
    return (now_buff, pyaudio.paContinue)

stream = p.open(format=pyaudio.paInt16,
                channels=1,
                rate=SAMPLE_RATE,
                output=True,
                frames_per_buffer=CHUNK_SIZE,
                stream_callback=callback) # 关键点

thread1 = threading.Thread(target=start_audio_receiver)
#thread2 = threading.Thread(target=print_data,daemon=True)

thread1.start()
time.sleep(2)
#stream.start_stream()

#thread2.start()

try:
    while thread1.is_alive():
        thread1.join(timeout=0.1)
except KeyboardInterrupt:
    print("\n[!] 检测到用户强制中断，正在清理并退出...")
print("程序正常退出！")

stream.stop_stream()
stream.close()
p.terminate()
