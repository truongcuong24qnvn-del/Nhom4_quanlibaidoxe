import sys
import tkinter as tk
from tkinter import messagebox
from ui import ParkingApp

def enable_windows_dpi_awareness():
    """Keep Tkinter crisp on Windows displays using 125%/150% scaling."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()
    except (AttributeError, OSError):
        pass

def main():
    print("Python runtime:",sys.version.split()[0])
    enable_windows_dpi_awareness()
    root=tk.Tk()
    try:
        ParkingApp(root)
        root.mainloop()
    except Exception as exc:
        messagebox.showerror("Loi khoi dong",str(exc))
        raise

if __name__=="__main__": main()
