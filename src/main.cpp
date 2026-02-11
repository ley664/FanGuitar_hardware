#include <Arduino.h>
#include <driver/i2s.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <freertos/ringbuf.h>

// --- 配置参数 ---
#define I2S_SAMPLE_RATE 44100   // 采样率 40kHz
#define ADC_INPUT ADC1_CHANNEL_6 // GPIO 34
#define ADC_INPUT_PIN 34           // GPIO 34 对应 ADC1_CHANNEL_6
#define I2S_NUM I2S_NUM_0
#define DMA_BUF_COUNT 4         // DMA 缓冲区数量
#define DMA_BUF_LEN 1024         // 每个缓冲区的大小（采样点数）
#define SERIAL_BAUD_RATE 921600 // 串口波特率
#define RING_BUF_SIZE (DMA_BUF_COUNT * DMA_BUF_LEN * sizeof(uint16_t)) // 环形缓冲区大小

/// --- 全局变量 ---
RingbufHandle_t adc_ringbuf;
RingbufHandle_t uart_ringbuf;

// --- 函数声明 ---
// 初始化 I2S ADC 模式
void setup_i2s_adc();
// 读取 I2S 数据并进行中值滤波的任务函数
void Task_ReadandMedianfilter(void *pvParameters);
// 快速求 5 个数的中位数
uint16_t fast_median_5(uint16_t a, uint16_t b, uint16_t c, uint16_t d, uint16_t e);

void setup() {
    // 开启高波特率串口
    Serial.begin(SERIAL_BAUD_RATE);
    
    // 初始化 I2S ADC
    setup_i2s_adc();

    adc_ringbuf = xRingbufferCreate(RING_BUF_SIZE, RINGBUF_TYPE_BYTEBUF);

    BaseType_t res = xTaskCreatePinnedToCore(Task_ReadandMedianfilter, "ReadAndFilter", 4096, NULL, 1, NULL, 0);
    if (res != pdTRUE) {
        Serial.println("Failed to create task");
    }

    Serial.println("Setup complete, starting main loop...");
}

void loop() {
    // 只需要这两个数组

    uint8_t  tx_buffer[DMA_BUF_LEN * 2]; // 存放打包后的 8-bit 协议数据

    size_t read_size;
    // 假设你的 Buffer 总大小是 8192
    // 我们尝试一次性读取最大可能的数据
    uint8_t *data = (uint8_t *)xRingbufferReceiveUpTo(adc_ringbuf, &read_size, 0, DMA_BUF_LEN * 2);

    if (data != NULL) {
        // 此时 read_size 就是当前缓冲区里积压的所有字节
        int count = read_size / 2;
        uint16_t *samples = (uint16_t *)data;
        
        for(int i = 0; i < count; i++) {
            uint16_t val = samples[i];
            tx_buffer[i * 2]     = ((val >> 6) << 2) | 0; 
            tx_buffer[i * 2 + 1] = ((val & 0x3F) << 2) | 1; 
        }

        // 处理完一定要归还！
        vRingbufferReturnItem(adc_ringbuf, (void *)data);


        // 批量发送
        Serial.write(tx_buffer, read_size);
    }
}

void setup_i2s_adc() {
    i2s_config_t i2s_config = {
        .mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX | I2S_MODE_ADC_BUILT_IN),
        .sample_rate = I2S_SAMPLE_RATE,
        .bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT,
        .channel_format = I2S_CHANNEL_FMT_ONLY_LEFT,
        .communication_format = I2S_COMM_FORMAT_STAND_I2S,
        .intr_alloc_flags = ESP_INTR_FLAG_LEVEL1,
        .dma_buf_count = DMA_BUF_COUNT,
        .dma_buf_len = DMA_BUF_LEN,
        .use_apll = false,
        .fixed_mclk = 0
    };

    // 安装 I2S 驱动
    i2s_driver_install(I2S_NUM, &i2s_config, 0, NULL);
    
    // 配置 I2S 使用内部 ADC
    i2s_set_adc_mode(ADC_UNIT_1, ADC_INPUT);
    
    // 启用 ADC 模式
    i2s_adc_enable(I2S_NUM);
    
    // 给 ADC 一点稳定时间
    delay(100);

    // 配置 ADC 输入引脚
    pinMode(ADC_INPUT_PIN, INPUT);
}

void Task_ReadandMedianfilter(void *pvParameters) 
{
    uint16_t buffer[DMA_BUF_LEN];        // 存放 I2S 读取的原始 16-bit 数据
    uint16_t new_buffer[DMA_BUF_LEN];     // 存放中值滤波后的数据
    size_t bytes_read;
    uint16_t static before_buffer[4] = {0}; // 存放前 5 个采样点的缓冲区

    while (1) 
    {
        // 定义一个用来接收信息的结构体
        size_t free_bytes, read_pos, write_pos, acquired_pos;

        // 读取数据到 buffer
        esp_err_t err = i2s_read(I2S_NUM, buffer, sizeof(buffer), &bytes_read, portMAX_DELAY);
        if (err != ESP_OK) 
        {
        // 缓冲区满了，存入失败
        }
        else
        {
            //printf("Read %d bytes from I2S\n", bytes_read);
            //BaseType_t res = xRingbufferSend(adc_ringbuf, buffer, bytes_read, 0);
            for(int i = 0; i < bytes_read / 2; i++) 
            {
                if(i == 0){
                    uint16_t val = fast_median_5(before_buffer[0], before_buffer[1], before_buffer[2], before_buffer[3], buffer[0] & 0x0FFF);
                    BaseType_t res = xRingbufferSend(adc_ringbuf, &val, 2, 0);
                    if(res != pdTRUE) {
                        // 发送失败，可能是环形缓冲区满了
                    }
                }

                if(i == 1){
                    uint16_t val = fast_median_5(before_buffer[1], before_buffer[2], before_buffer[3], buffer[0] & 0x0FFF, buffer[1] & 0x0FFF);
                    BaseType_t res = xRingbufferSend(adc_ringbuf, &val, 2, 0);
                    if(res != pdTRUE) {
                        // 发送失败，可能是环形缓冲区满了
                    }
                }

                if(i == 2){
                    uint16_t val = fast_median_5(before_buffer[2], before_buffer[3], buffer[0] & 0x0FFF, buffer[1] & 0x0FFF, buffer[2] & 0x0FFF);
                    BaseType_t res = xRingbufferSend(adc_ringbuf, &val, 2, 0);
                    if(res != pdTRUE) {
                        // 发送失败，可能是环形缓冲区满了
                    }
                }

                if(i == 3){
                    uint16_t val = fast_median_5(before_buffer[3], buffer[0] & 0x0FFF, buffer[1] & 0x0FFF, buffer[2] & 0x0FFF, buffer[3] & 0x0FFF);
                    BaseType_t res = xRingbufferSend(adc_ringbuf, &val, 2, 0);
                    if(res != pdTRUE) {
                        // 发送失败，可能是环形缓冲区满了
                    }
                }

                if(i >= 4){
                    uint16_t val = fast_median_5(buffer[i-4] & 0x0FFF, buffer[i-3] & 0x0FFF, buffer[i-2] & 0x0FFF, buffer[i-1] & 0x0FFF, buffer[i] & 0x0FFF);
                    BaseType_t res = xRingbufferSend(adc_ringbuf, &val, 2, 0);
                    if(res != pdTRUE) {
                        // 发送失败，可能是环形缓冲区满了
                    }
                }

                // 更新 before_buffer
                if(i == (bytes_read / 2) - 1) {
                    before_buffer[0] = buffer[i-3] & 0x0FFF;
                    before_buffer[1] = buffer[i-2] & 0x0FFF;
                    before_buffer[2] = buffer[i-1] & 0x0FFF;
                    before_buffer[3] = buffer[i] & 0x0FFF;
                }                
            }
            //Serial.println("Read from ring buffer and packed into tx_buffer, ready to send via Serial.");

            
        }

        // 这里可以添加读取环形缓冲区数据并进行处理的代码

    }
}


uint16_t fast_median_5(uint16_t a, uint16_t b, uint16_t c, uint16_t d, uint16_t e) {
    // 简单的宏：如果 a > b 就交换
    #define PIX_SORT(A,B) { if (A > B) { uint16_t t = A; A = B; B = t; } }

    // 只需要 6 次特定的比较操作，就能锁定中位数
    PIX_SORT(a, b); 
    PIX_SORT(c, d); 
    PIX_SORT(a, c); 
    PIX_SORT(b, d); 
    PIX_SORT(a, e); 
    PIX_SORT(c, e); 
    PIX_SORT(b, c); 
    PIX_SORT(b, e); 
    
    return c; // 此时 c 必定是中位数
}

/*****
#define ADC_PIN 2          // ADC 通道 (GPIO2)
#define BAUD_RATE 921600    // 最高USART速率
#define SAMPLE_RATE 48000   // 采样率

portMUX_TYPE timerMux = portMUX_INITIALIZER_UNLOCKED; //互斥锁
volatile int interruptCounter = 0;

void IRAM_ATTR onTimer();

void setup() {
  // 初始化高速串口
  Serial.begin(BAUD_RATE);
  
  // 配置ADC属性
  analogSetAttenuation(ADC_11db);
  analogReadResolution(12);
  
  //配置定时器
  hw_timer_t * timer = NULL;
  uint16_t Divider_Num = 80;
  timer = timerBegin(0, Divider_Num, true); // 设置分频数
  timerAttachInterrupt(timer, &onTimer, true);// 绑定ISR
  timerAlarmWrite(timer, 10, true); // 设置自动装填
  timerAlarmEnable(timer);

  // 配置GPIO
  pinMode(ADC_PIN, INPUT);
}

void loop() {
  while(interruptCounter)
  {
    // 读取原始 12-bit 数值
    int rawValue = analogRead(ADC_PIN);

    // 数据打包发送方案 (2 字节方案)
    // 将 12 位整数拆分为两个 6 位字节发送
    // 格式：highByte[高6位 + b00] lowByte[低6位 + b01]
    uint8_t highByte = (rawValue >> 6) & 0x3F;
    highByte = (highByte << 2) | 0x00;
    uint8_t lowByte = rawValue & 0x3F;
    lowByte = (lowByte << 2) | 0x01;

    // 连续发送两个字节 大端模式 大端先行
    Serial.write(highByte);
    Serial.write(lowByte);

    interruptCounter =0 ;
  }
}

// 中断服务函数ISR
void IRAM_ATTR onTimer() {
    portENTER_CRITICAL_ISR(&timerMux);   // Lock
    
    interruptCounter =1;

    portEXIT_CRITICAL_ISR(&timerMux);    // Unlock
}
****/