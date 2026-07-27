import os
import sys
import time
import cv2
import numpy as np
import pyautogui
import pygetwindow as gw

# ==============================================================================
# MuMu Player Macro Auto-Clicker (V5 - Multi-Theme & Fallback Coordinate Edition)
# ==============================================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# รองรับทั้ง Light Theme และ Dark Theme ของ MuMu Player 12
THREE_DOTS_TEMPLATES = [
    os.path.join(BASE_DIR, "three_dots_dark.png"),
    os.path.join(BASE_DIR, "three_dots.png")
]

OP_RECORDER_TEMPLATES = [
    os.path.join(BASE_DIR, "op_recorder_dark.png"),
    os.path.join(BASE_DIR, "op_recorder.png")
]

PLAY_BTN_IMG = os.path.join(BASE_DIR, "play_btn.png")
OP_HEADER_IMG = os.path.join(BASE_DIR, "op_recorder_header.png")

MACRO_TEMPLATES = {
    "vv": os.path.join(BASE_DIR, "macro_vv.png"),
    "oneBox": os.path.join(BASE_DIR, "macro_oneBox.png"),
    "AutoFarmMoneyEp1": os.path.join(BASE_DIR, "macro_AutoFarmMoneyEp1.png"),
    "Leavetoloby": os.path.join(BASE_DIR, "macro_Leavetoloby.png"),
}

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.3


def safe_print(msg):
    try:
        print(msg.encode('ascii', 'ignore').decode('ascii'))
    except Exception:
        pass


def get_specific_window(title_keywords):
    if isinstance(title_keywords, str):
        title_keywords = [title_keywords]

    all_wins = gw.getAllWindows()
    for kw in title_keywords:
        for w in all_wins:
            if w.title and kw.lower() in w.title.lower() and w.width > 50 and w.height > 50:
                try:
                    if w.isMinimized:
                        w.restore()
                    w.activate()
                    time.sleep(0.4)
                    safe_print(f"[Focus Window] '{w.title}' at (Left={w.left}, Top={w.top}, W={w.width}, H={w.height})")
                    return w, (w.left, w.top, w.width, w.height)
                except Exception as e:
                    safe_print(f"[Warning] Could not focus '{w.title}': {e}")
                    return w, (w.left, w.top, w.width, w.height)
    return None, None


def find_template_in_region(template_paths, region=None, threshold=0.55, scale_range=(0.6, 1.4), steps=17):
    if isinstance(template_paths, str):
        template_paths = [template_paths]

    for template_path in template_paths:
        if not os.path.exists(template_path):
            continue

        template = cv2.imread(template_path, cv2.IMREAD_UNCHANGED)
        if template is None:
            continue

        template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY) if len(template.shape) == 3 else template
        th, tw = template_gray.shape[:2]

        if region and region[2] > 0 and region[3] > 0:
            screenshot = pyautogui.screenshot(region=region)
            offset_x, offset_y = region[0], region[1]
        else:
            screenshot = pyautogui.screenshot()
            offset_x, offset_y = 0, 0

        screen_np = np.array(screenshot)
        screen_gray = cv2.cvtColor(screen_np, cv2.COLOR_RGB2GRAY)

        best_match = None

        for scale in np.linspace(scale_range[0], scale_range[1], steps):
            new_w, new_h = int(tw * scale), int(th * scale)
            if new_w < 5 or new_h < 5 or new_h > screen_gray.shape[0] or new_w > screen_gray.shape[1]:
                continue

            resized_template = cv2.resize(template_gray, (new_w, new_h))
            res = cv2.matchTemplate(screen_gray, resized_template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)

            if best_match is None or max_val > best_match[0]:
                best_match = (max_val, max_loc, (new_w, new_h), scale)

        if best_match and best_match[0] >= threshold:
            max_val, max_loc, (w, h), scale = best_match
            global_x = offset_x + max_loc[0] + w // 2
            global_y = offset_y + max_loc[1] + h // 2
            safe_print(f"  [Match Success] {os.path.basename(template_path)} | Match: {max_val*100:.1f}% | Global Pos: ({global_x}, {global_y})")
            return (global_x, global_y, max_loc, (w, h), scale)

    return None


def run_dual_window_automation(selected_macro_name, selected_row):
    safe_print(f"[Start Dual Window Automation V5] Macro: '{selected_macro_name}' (Row {selected_row})")

    # 0. ตรวจสอบว่าหน้าต่าง 'Operation Recorder' เปิดอยู่บนหน้าจอแล้วหรือไม่
    rec_win, rec_region = get_specific_window(["Operation Recorder", "บันทึกการทำงาน"])
    
    if not rec_win:
        # 1. หากยังไม่เปิด ให้โฟกัสหน้าต่างหลัก MuMu Player เพื่อเปิดเมนู
        main_win, main_region = get_specific_window(["MuMuPlayer", "MuMuNxDevice", "NemuPlayer"])

        pos_1 = find_template_in_region(THREE_DOTS_TEMPLATES, region=main_region, threshold=0.55)
        
        if pos_1:
            dots_x, dots_y = pos_1[0], pos_1[1]
        elif main_win:
            # Fallback พิกัดปุ่ม 3 จุดบนแถบเครื่องมือขวาบนของ MuMu 12
            dots_x = main_win.left + main_win.width - 85
            dots_y = main_win.top + 32
            safe_print(f"[Fallback 3-Dots] Using relative toolbar coordinates: ({dots_x}, {dots_y})")
        else:
            safe_print("[Error] Main MuMu window not found")
            return False

        pyautogui.click(dots_x, dots_y)
        time.sleep(1.2)

        # 2. กดเมนู Operation Recorder
        pos_2 = find_template_in_region(OP_RECORDER_TEMPLATES, region=main_region, threshold=0.55)
        
        if pos_2:
            op_x, op_y = pos_2[0], pos_2[1]
        elif main_win:
            # Fallback พิกัดเมนู Operation Recorder ในเมนูดรอปดาวน์
            op_x = dots_x - 120
            op_y = dots_y + 135
            safe_print(f"[Fallback Recorder Menu] Using relative dropdown coordinates: ({op_x}, {op_y})")
        else:
            return False

        pyautogui.click(op_x, op_y)
        time.sleep(2.0)

        # 3. ดึงโฟกัสหน้าต่างย่อย Operation Recorder ที่เปิดเด้งขึ้นมา
        rec_win, rec_region = get_specific_window(["Operation Recorder", "บันทึกการทำงาน"])
        if not rec_win and main_win:
            rec_region = main_region

    # 4. ค้นหาระดับแนวตั้ง Y ของมาโครที่เลือก
    target_y = None

    if selected_macro_name in MACRO_TEMPLATES:
        macro_match = find_template_in_region(MACRO_TEMPLATES[selected_macro_name], region=rec_region, threshold=0.55)
        if macro_match:
            target_y = macro_match[1]
            safe_print(f"[Target Lock] Found macro '{selected_macro_name}' at Y={target_y}")

    if target_y is None:
        header_match = find_template_in_region(OP_HEADER_IMG, region=rec_region, threshold=0.55)
        if header_match:
            win_y = header_match[1]
            scale = header_match[4]
            target_y = int(win_y + (65 * scale) + (selected_row - 1) * (72 * scale))
            safe_print(f"[Calculated Target Lock] Calculated Row {selected_row} at Y={target_y}")

    if target_y is None:
        safe_print("[Error] Y level for macro could not be determined")
        return False

    # 5. ค้นหาและกดปุ่ม Play สีฟ้า ▶ ในแนวระดับ Y เดียวกัน
    play_match = find_template_in_region(PLAY_BTN_IMG, region=rec_region, threshold=0.50)

    if play_match:
        final_x = play_match[0]
        final_y = target_y
        pyautogui.moveTo(final_x, final_y, duration=0.3)
        pyautogui.click(final_x, final_y)
        safe_print(f"[SUCCESS] Play button clicked at ({final_x}, {final_y})!")
        return True
    else:
        safe_print("[Error] Play button not found in Operation Recorder window")
        return False
