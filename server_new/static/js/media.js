/**
 * 本地多媒体压缩与录制模块 (media.js)
 */

// 图片智能压缩：缩放并逐步调整质量，直到体积小于 600KB
async function compressImageToMax600KB(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.readAsDataURL(file);
    reader.onload = (event) => {
      const img = new Image();
      img.src = event.target.result;
      img.onload = () => {
        let width = img.width;
        let height = img.height;
        const maxDim = 1600;

        if (width > maxDim || height > maxDim) {
          if (width > height) {
            height = Math.round((height * maxDim) / width);
            width = maxDim;
          } else {
            width = Math.round((width * maxDim) / height);
            height = maxDim;
          }
        }

        const canvas = document.createElement('canvas');
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0, width, height);

        let quality = 0.88;
        let base64 = canvas.toDataURL('image/jpeg', quality);

        while (base64.length * 0.75 / 1024 > 580 && quality > 0.2) {
          quality -= 0.12;
          base64 = canvas.toDataURL('image/jpeg', quality);
        }

        const finalSizeKb = Math.round(base64.length * 0.75 / 1024);
        resolve({ base64, sizeKb: finalSizeKb });
      };
      img.onerror = reject;
    };
    reader.onerror = reject;
  });
}

// 录音控制器类
class AudioRecorderController {
  constructor() {
    this.mediaRecorder = null;
    this.audioChunks = [];
    this.recordTimer = null;
    this.recordSeconds = 0;
    this.isRecording = false;
  }

  async start(onTick, onComplete, onError) {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      this.mediaRecorder = new MediaRecorder(stream);
      this.audioChunks = [];
      this.recordSeconds = 0;
      this.isRecording = true;

      this.mediaRecorder.ondataavailable = e => this.audioChunks.push(e.data);
      this.mediaRecorder.onstop = () => {
        const blob = new Blob(this.audioChunks, { type: 'audio/webm' });
        const sizeKb = blob.size / 1024;
        if (sizeKb > 1024) {
          onError(`录音体积超过 1MB (${sizeKb.toFixed(1)}KB)，已自动舍弃`);
          return;
        }

        const reader = new FileReader();
        reader.readAsDataURL(blob);
        reader.onloadend = () => {
          onComplete({
            base64: reader.result,
            duration: this.recordSeconds,
            sizeKb: Math.round(sizeKb)
          });
        };
      };

      this.mediaRecorder.start();
      this.recordTimer = setInterval(() => {
        this.recordSeconds++;
        onTick(this.recordSeconds);
        if (this.recordSeconds >= 60) {
          this.stop();
        }
      }, 1000);

    } catch (err) {
      onError(`无法获取麦克风: ${err.message}`);
    }
  }

  stop() {
    if (this.mediaRecorder && this.isRecording) {
      this.mediaRecorder.stop();
      clearInterval(this.recordTimer);
      this.isRecording = false;
    }
  }
}

