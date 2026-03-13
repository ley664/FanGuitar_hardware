import numpy as np
import matplotlib.pyplot as plt
from scipy import signal

# 1. 生成原始信号与噪声
t = np.linspace(0, 1, 1000)
clean = np.sin(2 * np.pi * 5 * t)
noise = np.random.normal(0, 0.4, size=t.shape)
noisy_signal = clean + noise +1

# 2. FIR 滤波（移动平均）
b_fir = np.ones(30) / 30
filtered_fir = signal.lfilter(b_fir, 1, noisy_signal)

# 3. IIR 滤波（巴特沃斯低通滤波器）
# 我们设计一个 4 阶的滤波器，截止频率设为 0.05（归一化频率）
# fs=1000Hz 时，0.05 对应 25Hz 左右
b_iir, a_iir = signal.butter(4, 0.005, btype='high')
filtered_iir = signal.lfilter(b_iir, a_iir, noisy_signal)

# 4. 绘图对比
plt.figure(figsize=(12, 6))
plt.plot(t, noisy_signal, label='Noisy Original', alpha=0.3, color='gray')
plt.plot(t, filtered_fir, label='FIR (30pt Moving Avg)', color='red', linewidth=1.5)
plt.plot(t, filtered_iir, label='IIR (4th order Butterworth)', color='blue', linewidth=1.5)

plt.legend()
plt.title("Filter Comparison: FIR vs IIR")
plt.xlabel("Time [s]")
plt.ylabel("Amplitude")
plt.grid(True)
plt.show()