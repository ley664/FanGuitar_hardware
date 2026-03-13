import pyaudio
import numpy as np
import time

SAMPLE_RATE = 44100
CHUNK = 2048  # 稍微加大 CHUNK，给计算留更多时间
FREQUENCY = 440.0
t_global = 0

p = pyaudio.PyAudio()

# 定义回调函数
def callback(in_data, frame_count, time_info, status):
    global t_global
    # 在这里直接计算下一块数据
    t = np.linspace(t_global, t_global + frame_count/SAMPLE_RATE, frame_count, endpoint=False)
    data = (np.sin(2 * np.pi * FREQUENCY * t) * 0.5*0.5+0.5).astype(np.float32)
    t_global += frame_count/SAMPLE_RATE
    
    # 返回数据和状态码（pyaudio.paContinue 表示继续播放）
    return (data.tobytes(), pyaudio.paContinue)

# 开启流时指定 callback
stream = p.open(format=pyaudio.paFloat32,
                channels=1,
                rate=SAMPLE_RATE,
                output=True,
                frames_per_buffer=CHUNK,
                stream_callback=callback) # 关键点

stream.start_stream()

print("回调模式启动，这是最稳的播放方式...")
try:
    while stream.is_active():
        time.sleep(0.1)  # 主线程现在完全空闲了，可以干别的
except KeyboardInterrupt:
    pass

stream.stop_stream()
stream.close()
p.terminate()