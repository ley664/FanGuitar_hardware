import threading
import time
import queue

q = queue.Queue(maxsize = 50)

def creat_data ():
    for i in range(100):
        q.put(i)
        time.sleep(0.1)

def print_data ():
    a = 0
    while True:
        a += q.get()
        print(a)

thread1 = threading.Thread(target=creat_data)
thread2 = threading.Thread(target=print_data,daemon=True)

thread1.start()
time.sleep(1)
thread2.start()

try:
    while thread1.is_alive():
        thread1.join(timeout=0.1)
except KeyboardInterrupt:
    print("\n[!] 检测到用户强制中断，正在清理并退出...")
print("所有切片任务处理完毕！")