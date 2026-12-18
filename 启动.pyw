"""
双击此文件即可启动注意力训练系统
"""
import os
import sys

# 确保工作目录正确
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    import traceback
    from tkinter import messagebox
    import tkinter as tk

    try:
        from main import App
        app = App()
        app.mainloop()
    except Exception:
        err = traceback.format_exc()
        print(err)
        # 写入错误日志
        with open("error_log.txt", "w", encoding="utf-8") as f:
            f.write(err)
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(
                "启动错误",
                f"程序出错了，请将 error_log.txt 发送给我查看：\n\n{err[:500]}"
            )
        except Exception:
            pass
