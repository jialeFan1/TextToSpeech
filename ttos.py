import os
import re
import threading
import requests
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinterdnd2 import DND_FILES, TkinterDnD

# ─── Configurable Options ─────────────────────────────────────────────────────
API_KEY = "yourkeyy"
VOICE_ID = "e5WNhrdI30aXpS2RSGm1"
MODEL_ID = "eleven_turbo_v2_5"
CHAR_LIMIT = 40000
OUTPUT_FORMAT = "mp3_22050_32"
OPTIMIZE_STREAMING_LATENCY = 0
VOICE_SETTINGS = {
    "stability": 0.50,
    "similarity_boost": 0.25,
    "style": 0.3,
    "use_speaker_boost": True
}
# ───────────────────────────────────────────────────────────────────────────────

def split_by_sentence(text, limit):
    """Split text into chunks ≤ limit chars, breaking only at sentence boundaries."""
    sentences = re.split(r'(?<=[。\.!?])\s*', text)
    chunks, buf = [], ""
    for s in sentences:
        if len(buf) + len(s) > limit:
            if buf:
                chunks.append(buf.strip())
                buf = ""
        buf += s
    if buf:
        chunks.append(buf.strip())
    return chunks

def tts_chunk(text, filename):
    """Call ElevenLabs TTS API for one chunk and save as filename."""
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}"
    headers = {
        "xi-api-key": API_KEY,
        "Content-Type": "application/json"
    }
    params = {
        "optimize_streaming_latency": OPTIMIZE_STREAMING_LATENCY,
        "output_format": OUTPUT_FORMAT
    }
    payload = {
        "text": text,
        "model_id": MODEL_ID,
        "voice_settings": VOICE_SETTINGS
    }
    resp = requests.post(url, headers=headers, params=params, json=payload)
    resp.raise_for_status()
    with open(filename, "wb") as f:
        f.write(resp.content)

class TTSApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("ElevenLabs 批量 TTS Converter")
        self.geometry("550x240")
        self.configure(padx=10, pady=10)

        # 文件路径输入框
        self.entry = ttk.Entry(self, width=60)
        self.entry.pack(pady=(0,10))
        self.entry.drop_target_register(DND_FILES)
        self.entry.dnd_bind('<<Drop>>', self.on_drop)

        # 选择文件按钮
        self.choose_btn = ttk.Button(self, text="选择文件…", command=self.choose_file)
        self.choose_btn.pack(pady=(0,10))

        # 开始按钮
        self.btn = ttk.Button(self, text="开始转换", command=self.on_start, state="disabled")
        self.btn.pack(pady=(0,10))

        # 进度条和状态
        self.progress = ttk.Progressbar(self, length=500, mode="determinate")
        self.progress.pack(pady=(0,5))
        self.status = ttk.Label(self, text="还未开始")
        self.status.pack()

    def choose_file(self):
        path = filedialog.askopenfilename(filetypes=[("Text Files", "*.txt")])
        if path:
            self.entry.delete(0, tk.END)
            self.entry.insert(0, path)
            self.btn.config(state="normal")
            self.status.config(text="已加载文件，点击「开始转换」")

    def on_drop(self, event):
        path = event.data.strip('{}')
        if os.path.isfile(path) and path.lower().endswith(".txt"):
            self.entry.delete(0, tk.END)
            self.entry.insert(0, path)
            self.btn.config(state="normal")
            self.status.config(text="已加载文件，点击「开始转换」")
        else:
            messagebox.showerror("错误", "请拖入一个 .txt 文件")

    def on_start(self):
        txt_path = self.entry.get()
        if not os.path.isfile(txt_path):
            messagebox.showerror("错误", "无效的文件路径")
            return
        self.btn.config(state="disabled")
        threading.Thread(target=self.run_tts, args=(txt_path,), daemon=True).start()

    def run_tts(self, txt_path):
        try:
            folder = os.path.dirname(txt_path)
            with open(txt_path, "r", encoding="utf-8") as f:
                text = f.read()
            chunks = split_by_sentence(text, CHAR_LIMIT)
            total = len(chunks)
            self.progress["maximum"] = total
            for i, chunk in enumerate(chunks, 1):
                session = ((i-1)//6)+1
                pos = ((i-1)%6)+1
                filename = os.path.join(folder, f"{session}-{pos}.mp3")
                self._update_status(f"[{i}/{total}] 生成 {os.path.basename(filename)}")
                tts_chunk(chunk, filename)
                self.progress["value"] = i
            self._update_status("全部完成！")
            messagebox.showinfo("完成", "所有音频已生成并保存。")
        except Exception as e:
            messagebox.showerror("运行出错", str(e))
            self._update_status("出错，请查看日志")
        finally:
            self.btn.config(state="normal")

    def _update_status(self, msg):
        self.after(0, lambda: self.status.config(text=msg))

if __name__ == "__main__":
    app = TTSApp()
    app.mainloop()
