import numpy as np
import matplotlib.pyplot as plt
from scipy import signal
from scipy.ndimage import median_filter

from scipy.io import wavfile

sample_rate = 44100  # 采样率

# 自动处理换行符和空格
time = 0
with open("timerecording_raw.dat", 'r') as f:
    line = f.readline()
    time = float(line[2:])

data_raw = np.loadtxt("timerecording_raw.dat", dtype=np.int16)
t = np.linspace(0,time,data_raw.size)

data_float = data_raw.astype(np.float32)

data = median_filter(data_float, size=5)


b_iir, a_iir = signal.butter(1, 0.005, btype='high')
filtered_iir = signal.lfilter(b_iir, a_iir, data)

#filtered_iir = median_filter(filtered_iir, size=5)

filtered_output = np.array(filtered_iir)
outiir = (filtered_output).astype(np.int16)*20

print(data.shape)
print(data)

wavfile.write('output_audio0.wav', sample_rate, data)
wavfile.write('output_audiofit1.wav', sample_rate, outiir)

print("音频文件已生成！")


plt.figure(figsize=(12, 6))
plt.plot(t, data, label='Noisy Original', alpha=0.3, color='gray',lw = 0.5)
plt.plot(t, outiir, label='IIR (4th order Butterworth)', color='blue', linewidth=1.5)



plt.legend()
plt.title("Filter Comparison: FIR vs IIR")
plt.xlabel("Time [s]")
plt.ylabel("Amplitude")
plt.grid(True)
plt.show()