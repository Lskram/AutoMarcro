import os
import sys
import time
import threading
import subprocess
import io
import cv2
import numpy as np
from PIL import Image
import pyautogui

# นำเข้าสคริปต์ mumu_auto_prototype สำหรับสั่งงาน MuMu Player
import mumu_auto_prototype as macro_bot

SCRATCH_DIR = r"C:\Users\UsEr\.gemini\antigravity\scratch"
DAEMON_CHECK = os.path.join(SCRATCH_DIR, "daemon_check.py")
SOLVER_SCRIPT = os.path.join(SCRATCH_DIR, "solve_until_done.py")
ADB_PATH = r"D:\Program Files\Netease\MuMuPlayer\nx_main\adb.exe"
ADB_PORT = "127.0.0.1:16384"

class AutoFarmEngine:
    def __init__(self):
        self.is_running = False
        self.is_paused = False

        self.macro_part1 = "AutoFarmMoneyEp1"
        self.row_part1 = 3
        self.macro_part3 = "Leavetoloby"
        self.row_part3 = 4

        self.loop_count = 0
        self.cards_solved = 0
        self.status = "IDLE"  # IDLE, PART_1_RUNNING, PART_2_CHECKING, PART_3_RUNNING, PAUSED
        self.log_messages = []
        self.thread = None
        self.stream_thread = None
        self.latest_frame_bytes = None
        self.latest_cv2_image = None
        self._lock = threading.Lock()

        # เริ่มต้น High-Speed 0.3s Streamer Thread
        self.stream_active = True
        self.stream_thread = threading.Thread(target=self._high_speed_stream_loop, daemon=True)
        self.stream_thread.start()

    def log(self, message):
        timestamp = time.strftime("%H:%M:%S")
        formatted_msg = f"[{timestamp}] {message}"
        try:
            print(formatted_msg.encode('ascii', 'ignore').decode('ascii'))
        except Exception:
            pass
        with self._lock:
            self.log_messages.append(formatted_msg)
            if len(self.log_messages) > 100:
                self.log_messages.pop(0)

    def _high_speed_stream_loop(self):
        """
        ระบบฉายภาพหน้าจอสด 0.3 วินาที (300ms Interval High-Speed Frame Streamer)
        ดึงภาพความละเอียด 1600x900 ตรงจาก ADB ของ MuMu Player 12
        """
        placeholder = Image.new('RGB', (640, 360), color=(15, 23, 42))
        buf = io.BytesIO()
        placeholder.save(buf, format='JPEG')
        self.latest_frame_bytes = buf.getvalue()

        while self.stream_active:
            frame_fetched = False

            # 1. ดึง Frame Buffer 1600x900 โดยตรงจาก ADB ของ MuMu Player 12
            if os.path.exists(ADB_PATH):
                try:
                    res = subprocess.run([ADB_PATH, '-s', ADB_PORT, 'exec-out', 'screencap', '-p'], capture_output=True, timeout=1.5)
                    if res.returncode == 0 and len(res.stdout) > 1000:
                        img_np = cv2.imdecode(np.frombuffer(res.stdout, np.uint8), cv2.IMREAD_COLOR)
                        if img_np is not None:
                            with self._lock:
                                self.latest_cv2_image = img_np
                            
                            h, w, _ = img_np.shape
                            small_img = cv2.resize(img_np, (720, int(720 * h / w)))
                            _, encoded_jpg = cv2.imencode('.jpg', small_img, [cv2.IMWRITE_JPEG_QUALITY, 75])
                            
                            with self._lock:
                                self.latest_frame_bytes = encoded_jpg.tobytes()
                            frame_fetched = True
                except Exception:
                    pass

            # 2. หาก ADB ไม่ตอบสนอง ให้ใช้ Win32 Screenshot เป็นระบบสำรอง
            if not frame_fetched:
                try:
                    win, region = macro_bot.get_specific_window(["MuMuPlayer", "MuMuNxDevice", "Operation Recorder"])
                    if region and region[2] > 50 and region[3] > 50:
                        screenshot = pyautogui.screenshot(region=region)
                    else:
                        screenshot = pyautogui.screenshot()

                    screenshot.thumbnail((720, 480))
                    img_byte_arr = io.BytesIO()
                    screenshot.save(img_byte_arr, format='JPEG', quality=70)
                    
                    with self._lock:
                        self.latest_frame_bytes = img_byte_arr.getvalue()
                except Exception:
                    pass

            time.sleep(0.3)

    def get_latest_frame(self):
        with self._lock:
            return self.latest_frame_bytes

    def get_status_summary(self):
        with self._lock:
            return {
                "is_running": self.is_running,
                "is_paused": self.is_paused,
                "status": self.status,
                "macro_part1": self.macro_part1,
                "row_part1": self.row_part1,
                "macro_part3": self.macro_part3,
                "row_part3": self.row_part3,
                "loop_count": self.loop_count,
                "cards_solved": self.cards_solved,
                "logs": list(self.log_messages[-25:])
            }

    def start(self, macro_part1="AutoFarmMoneyEp1", row_part1=3, macro_part3="Leavetoloby", row_part3=4):
        if self.is_running:
            self.log("[Warning] System is already running")
            return False

        self.macro_part1 = macro_part1
        self.row_part1 = row_part1
        self.macro_part3 = macro_part3
        self.row_part3 = row_part3

        self.is_running = True
        self.is_paused = False
        self.thread = threading.Thread(target=self._farm_loop, daemon=True)
        self.thread.start()
        self.log(f"[Start] Auto Farm Activated (Part 1: '{self.macro_part1}', Part 3: '{self.macro_part3}')")
        return True

    def stop(self):
        if not self.is_running:
            return False
        self.is_running = False
        self.status = "IDLE"
        self.log("[Stop] Auto Farm Stopped")
        return True

    def toggle_pause(self):
        self.is_paused = not self.is_paused
        state_str = "PAUSED" if self.is_paused else "RESUMED"
        self.log(f"[Pause] System state: {state_str}")
        return self.is_paused

    def check_and_solve_captcha(self):
        """
        ส่วนที่ 2: ตรวจจับการ์ด / CAPTCHA Modal ผ่าน 0.3s Streamer Frame Analysis
        """
        self.log("[Part 2/3] Checking Card / CAPTCHA via 0.3s Direct ADB Stream...")
        
        if os.path.exists(DAEMON_CHECK):
            try:
                res = subprocess.run([sys.executable, DAEMON_CHECK], capture_output=True, text=True, timeout=8)
                if res.returncode == 0:
                    self.log("[CAPTCHA Detected] Modal found on screen!")
                    self.log("[Auto-Solver] Launching solver engine...")

                    if os.path.exists(SOLVER_SCRIPT):
                        solver_res = subprocess.run([sys.executable, SOLVER_SCRIPT], timeout=60)
                        if solver_res.returncode == 0:
                            self.cards_solved += 1
                            self.log(f"[Solved] CAPTCHA cleared! Total solved: {self.cards_solved}")
                            return True
                        else:
                            self.log(f"[Warning] CAPTCHA Solver Exit Code: {solver_res.returncode}")
                    else:
                        self.log("[Error] solve_until_done.py not found")
                else:
                    self.log("[Clean] No Card or CAPTCHA detected")
            except Exception as e:
                self.log(f"[Clean] Screen clean ({e})")
        else:
            self.log("[Skip] daemon_check script not found")

        return False

    def _farm_loop(self):
        while self.is_running:
            if self.is_paused:
                self.status = "PAUSED"
                time.sleep(1)
                continue

            self.loop_count += 1
            self.log(f"--- Starting Auto Farm Loop #{self.loop_count} ---")
            self.log(f"--- [Part 1: {self.macro_part1} | Part 3: {self.macro_part3}] ---")

            # ------------------------------------------------------------------
            # ส่วนที่ 1: AutoMacro รันสคริปต์มาโครแรก (Part 1)
            # ------------------------------------------------------------------
            self.status = "PART_1_RUNNING"
            self.log(f"[Part 1/3] Running macro: '{self.macro_part1}' (Row {self.row_part1})...")
            
            try:
                success_1 = macro_bot.run_dual_window_automation(
                    selected_macro_name=self.macro_part1,
                    selected_row=self.row_part1
                )
                if success_1:
                    self.log(f"[Part 1/3] Macro '{self.macro_part1}' executed successfully")
                else:
                    self.log(f"[Part 1/3] Macro '{self.macro_part1}' execution failed")
            except Exception as e:
                self.log(f"[Part 1/3 Error] {e}")

            if not self.is_running: break
            time.sleep(3)

            # ------------------------------------------------------------------
            # ส่วนที่ 2: Autofarm-Capcha ตรวจสอบการ์ด / CAPTCHA ผ่าน 0.3s Streamer
            # ------------------------------------------------------------------
            self.status = "PART_2_CHECKING"
            try:
                self.check_and_solve_captcha()
            except Exception as e:
                self.log(f"[Part 2 Error] {e}")

            if not self.is_running: break
            time.sleep(2)

            # ------------------------------------------------------------------
            # ส่วนที่ 3: AutoMacro รันสคริปต์มาโครซ้ำ (Part 3)
            # ------------------------------------------------------------------
            self.status = "PART_3_RUNNING"
            self.log(f"[Part 3/3] Running macro: '{self.macro_part3}' (Row {self.row_part3})...")
            
            try:
                success_3 = macro_bot.run_dual_window_automation(
                    selected_macro_name=self.macro_part3,
                    selected_row=self.row_part3
                )
                if success_3:
                    self.log(f"[Part 3/3] Macro '{self.macro_part3}' executed successfully")
                else:
                    self.log(f"[Part 3/3] Macro '{self.macro_part3}' execution failed")
            except Exception as e:
                self.log(f"[Part 3 Error] {e}")

            self.log(f"[Loop #{self.loop_count} Complete] Waiting 5 seconds for next loop...")
            
            for _ in range(5):
                if not self.is_running: break
                time.sleep(1)

        self.status = "IDLE"
        self.log("[Finished] Auto Farm Loop Completed")

# Global Instance
engine = AutoFarmEngine()
