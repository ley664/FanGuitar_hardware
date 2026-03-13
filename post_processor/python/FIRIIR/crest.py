import numpy as np
import matplotlib.pyplot as plt

# 1. 参数设置
fs = 1000          # 采样率
duration = 1.0     # 持续 1 秒
t = np.linspace(0, duration, fs, endpoint=False)

# 2. 生成信号：5Hz 基频 + 50Hz 干扰 + 随机白噪声
clean = np.sin(2 * np.pi * 5 * t)
interference = 0.5 * np.sin(2 * np.pi * 50 * t)
noise = np.random.normal(0, 0.3, t.shape)
noisy_signal = clean + interference + noise +1

# 3. 保存为文本文件，方便 C++ 读取
# 每一行一个浮点数
np.savetxt('input_signal.txt', noisy_signal)

print("杂波信号已生成并保存到 'input_signal.txt'")

# 预览一下
plt.figure(figsize=(10, 4))
plt.plot(t[:200], noisy_signal[:200]) # 只看前 200 个点
plt.title("Noisy Signal (Preview)")
plt.show()