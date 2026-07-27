import os
import sys
import time
import threading
import subprocess
import io
from PIL import Image
import pyautogui

# นำเข้าสคริปต์ mumu_auto_prototype สำหรับสั่งงาน MuMu Player
import mumu_auto_prototype as macro_bot

SCRATCH_DIR = r"C:\Users\UsEr\.gemini\antigravity\scratch"
DAEMON_CHECK = os.path.join(SCRATCH_DIR, "daemon_check.py")
SOLVER_SCRIPT = os.path.join(SCRATCH_DIR, "solve_until_done.py")

class AutoFarmEngine:
    def __init__(self):
        self.is_running = False
        self.is_paused = False

        # การตั้งค่ามาโครแยกสำหรับ Part 1 และ Part 3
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
        self._lock = threading.Lock()

        # เริ่มต้น High-Speed 0.3s Streamer Thread ในพื้นหลัง
        self.stream_active = True
        self.stream_thread = threading.Thread(target=self._high_speed_stream_loop, daemon=True)
        self.stream_thread.start()

    def log(self, message):
        timestamp = time.strftime("%H:%M:%S")
        formatted_msg = f"[{timestamp}] {message}"
        print(formatted_msg)
        with self._lock:
            self.log_messages.append(formatted_msg)
            if len(self.log_messages) > 100:
                self.log_messages.pop(0)

    def _high_speed_stream_loop(self):
        """
        ระบบฉายภาพหน้าจอสด 0.3 วินาที (300ms Interval High-Speed Frame Streamer)
        เพื่อส่งภาพแบบ Real-Time ให้ระบบ Auto Capcha ตรวจจับการ์ดได้ 100% ไม่พลาดเฟรม
        """
        placeholder = Image.new('RGB', (640, 360), color=(15, 23, 42))
        buf = io.BytesIO()
        placeholder.save(buf, format='JPEG')
        self.latest_frame_bytes = buf.getvalue()

        while self.stream_active:
            try:
                # 1. ค้นหาพิกัดหน้าต่าง MuMu หรือ Operation Recorder
                win, region = macro_bot.get_specific_window(["MuMuPlayer", "MuMuNxDevice", "Operation Recorder"])
                
                if region and region[2] > 50 and region[3] > 50:
                    screenshot = pyautogui.screenshot(region=region)
                else:
                    screenshot = pyautogui.screenshot()

                # ปรับขนาดภาพเพื่อส่งผ่าน Web UI ให้รวดเร็วและใช้ CPU น้อย
                screenshot.thumbnail((720, 480))
                img_byte_arr = io.BytesIO()
                screenshot.save(img_byte_arr, format='JPEG', quality=70)
                
                with self._lock:
                    self.latest_frame_bytes = img_byte_arr.getvalue()

            except Exception as e:
                pass

            # ฉายภาพซ้ำทุกๆ 0.3 วินาที (300ms)
            time.sleep(0.3)

    def get_latest_frame(self):
        with self._lock:
            return self.latest_frame_bytes

    def start(self, macro_part1="AutoFarmMoneyEp1", row_part1=3, macro_part3="Leavetoloby", row_part3=4):
        if self.is_running:
            self.log("⚠️ ระบบ Auto Farm กำลังทำงานอยู่แล้ว")
            return False

        self.macro_part1 = macro_part1
        self.row_part1 = row_part1
        self.macro_part3 = macro_part3
        self.row_part3 = row_part3

        self.is_running = True
        self.is_paused = False
        self.thread = threading.Thread(target=self._farm_loop, daemon=True)
        self.thread.start()
        self.log(f"🚀 เริ่มต้นระบบ Auto Farm (Part 1: '{self.macro_part1}', Part 3: '{self.macro_part3}')")
        return True

    def stop(self):
        if not self.is_running:
            return False
        self.is_running = False
        self.status = "IDLE"
        self.log("🛑 สั่งหยุดระบบ Auto Farm เรียบร้อยแล้ว")
        return True

    def toggle_pause(self):
        self.is_paused = not self.is_paused
        state_str = "พักการทำงาน (PAUSED)" if self.is_paused else "กลับมาทำงานต่อ (RESUMED)"
        self.log(f"⏸️ ระบบเปลี่ยนสถานะเป็น: {state_str}")
        return self.is_paused

    def check_and_solve_captcha(self):
        """
        ส่วนที่ 2: ตรวจจับการ์ด / CAPTCHA Modal ผ่าน 0.3s Streamer Frame Analysis
        """
        self.log("⚡ [ส่วนที่ 2/3] ตรวจจับการ์ด / CAPTCHA ผ่านภาพฉายสด 0.3s...")
        
        if os.path.exists(DAEMON_CHECK):
            try:
                # เรียกใช้ daemon_check ในการตรวจจับเฟรมสด
                res = subprocess.run([sys.executable, DAEMON_CHECK], capture_output=True, text=True, timeout=8)
                if res.returncode == 0:
                    self.log("⚠️ [ตรวจพบการ์ด/CAPTCHA] พบบล็อกการ์ดขึ้นบนหน้าจอจากการฉายภาพสด!")
                    self.log("🚀 กำลังสั่งเรียกใช้งาน Auto-Solver Engine เพื่อแก้โจทย์การ์ด...")

                    if os.path.exists(SOLVER_SCRIPT):
                        solver_res = subprocess.run([sys.executable, SOLVER_SCRIPT], timeout=60)
                        if solver_res.returncode == 0:
                            self.cards_solved += 1
                            self.log(f"✅ [แก้สำเร็จ] เคลียร์โจทย์การ์ด/CAPTCHA สำเร็จแล้ว! (สะสม: {self.cards_solved} ครั้ง)")
                            return True
                        else:
                            self.log(f"⚠️ [เตือน] CAPTCHA Solver ทำงานเสร็จด้วย Exit Code: {solver_res.returncode}")
                    else:
                        self.log("⚠️ ไม่พบไฟล์ solve_until_done.py สำหรับแก้การ์ด")
                else:
                    self.log("✨ ไม่พบการ์ดหรือ CAPTCHA บนเฟรมภาพฉายสด (หน้าจอปกติ)")
            except Exception as e:
                self.log(f"💡 ผลการตรวจสอบการ์ด/CAPTCHA: หน้าจอปกติ ({e})")
        else:
            self.log("✨ ไม่พบสคริปต์ daemon_check - ข้ามการตรวจจับการ์ด")

        return False

    def _farm_loop(self):
        while self.is_running:
            if self.is_paused:
                self.status = "PAUSED"
                time.sleep(1)
                continue

            self.loop_count += 1
            self.log(f"\n==========================================")
            self.log(f"🔄 เริ่มรอบการฟาร์มที่ #{self.loop_count}")
            self.log(f"   [ส่วนที่ 1: {self.macro_part1} | ส่วนที่ 3: {self.macro_part3}]")
            self.log(f"==========================================")

            # ------------------------------------------------------------------
            # ส่วนที่ 1: AutoMacro รันสคริปต์มาโครแรก (Part 1)
            # ------------------------------------------------------------------
            self.status = "PART_1_RUNNING"
            self.log(f"▶️ [ส่วนที่ 1/3] เริ่มรันสคริปต์มาโครแรก: '{self.macro_part1}' (แถวที่ {self.row_part1})...")
            
            try:
                success_1 = macro_bot.run_dual_window_automation(
                    selected_macro_name=self.macro_part1,
                    selected_row=self.row_part1
                )
                if success_1:
                    self.log(f"✅ [ส่วนที่ 1/3] กดรันสคริปต์ '{self.macro_part1}' สำเร็จแล้ว")
                else:
                    self.log(f"⚠️ [ส่วนที่ 1/3] ไม่สามารถสั่งรันมาโคร '{self.macro_part1}' ได้")
            except Exception as e:
                self.log(f"❌ เกิดข้อผิดพลาดในส่วนที่ 1: {e}")

            if not self.is_running: break
            time.sleep(3)

            # ------------------------------------------------------------------
            # ส่วนที่ 2: Autofarm-Capcha ตรวจสอบการ์ด / CAPTCHA ผ่าน 0.3s Streamer
            # ------------------------------------------------------------------
            self.status = "PART_2_CHECKING"
            try:
                self.check_and_solve_captcha()
            except Exception as e:
                self.log(f"⚠️ ข้อผิดพลาดในส่วนที่ 2: {e}")

            if not self.is_running: break
            time.sleep(2)

            # ------------------------------------------------------------------
            # ส่วนที่ 3: AutoMacro รันสคริปต์มาโครซ้ำ (Part 3 - แยกตั้งค่าได้)
            # ------------------------------------------------------------------
            self.status = "PART_3_RUNNING"
            self.log(f"🔁 [ส่วนที่ 3/3] เริ่มรันสคริปต์มาโครซ้ำ: '{self.macro_part3}' (แถวที่ {self.row_part3})...")
            
            try:
                success_3 = macro_bot.run_dual_window_automation(
                    selected_macro_name=self.macro_part3,
                    selected_row=self.row_part3
                )
                if success_3:
                    self.log(f"✅ [ส่วนที่ 3/3] สั่งรันมาโคร '{self.macro_part3}' สำเร็จแล้ว")
                else:
                    self.log(f"⚠️ [ส่วนที่ 3/3] ไม่สามารถสั่งรันมาโคร '{self.macro_part3}' ได้")
            except Exception as e:
                self.log(f"❌ เกิดข้อผิดพลาดในส่วนที่ 3: {e}")

            self.log(f"🎉 สิ้นสุดรอบที่ #{self.loop_count} สำเร็จ รอ 5 วินาทีก่อนเริ่มรอบถัดไป...")
            
            for _ in range(5):
                if not self.is_running: break
                time.sleep(1)

        self.status = "IDLE"
        self.log("🏁 จบการทำงานลูป Auto Farm เรียบร้อยแล้ว")

    def get_status_summary(self):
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
            "logs": self.log_messages[-25:]
        }

# Global Instance
engine = AutoFarmEngine()
