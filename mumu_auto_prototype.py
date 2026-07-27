import os
import sys
import time
import cv2
import numpy as np
import pyautogui
import pygetwindow as gw

# ==============================================================================
# MuMu Player Macro Auto-Clicker (V4 - Dual Window Handle Tracking Edition)
# ==============================================================================
# ฟีเจอร์แก้ปัญหาเมื่อขยับทั้งหน้าต่างหลัก MuMu และหน้าต่าง Operation Recorder:
# 1. Independent Window Handle Search: แยกติดตาม Window Handle ของหน้าต่างหลักและหน้าต่างย่อย
# 2. Main Window Target: โฟกัสและคลิกเมนูจากหน้าต่างหลัก MuMuPlayer
# 3. Recorder Window Target: เมื่อหน้าต่าง 'Operation Recorder' เด้งออกมา แยกจับพิกัด
#    ของหน้าต่างย่อยโดยเฉพาะ ไม่สนว่าจะถูกลากไปวางไว้คนละจอหรือคนละมุม!
# ==============================================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
THREE_DOTS_IMG = os.path.join(BASE_DIR, "three_dots.png")
OP_RECORDER_IMG = os.path.join(BASE_DIR, "op_recorder.png")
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


def get_specific_window(title_keywords):
    """
    ค้นหาและเปิดโฟกัสหน้าต่างที่มีชื่อสอดคล้องกับ title_keywords
    """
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
                    print(f"🪟 [Found Specific Window] '{w.title}' ที่พิกัด (Left={w.left}, Top={w.top}, W={w.width}, H={w.height})")
                    return w, (w.left, w.top, w.width, w.height)
                except Exception as e:
                    print(f"⚠️ ไม่สามารถโฟกัสหน้าต่าง '{w.title}': {e}")
                    return w, (w.left, w.top, w.width, w.height)
    return None, None


def find_template_in_region(template_path, region=None, threshold=0.65, scale_range=(0.6, 1.4), steps=17):
    """
    ค้นหารูปภาพแบบ Multi-Scale จำกัดเฉพาะโซน region ของหน้าต่างนั้นๆ
    """
    if not os.path.exists(template_path):
        return None

    template = cv2.imread(template_path, cv2.IMREAD_UNCHANGED)
    if template is None:
        return None

    template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY) if len(template.shape) == 3 else template
    th, tw = template_gray.shape[:2]

    # แคปหน้าจอเฉพาะในขอบเขต region ของหน้าต่างเป้าหมาย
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
        print(f"  [Match Success] {os.path.basename(template_path)} | Match: {max_val*100:.1f}% | Global Pos: ({global_x}, {global_y})")
        return (global_x, global_y, max_loc, (w, h), scale)

    return None


def run_dual_window_automation(selected_macro_name, selected_row):
    print("\n" + "="*65)
    print(f"🚀 เริ่มระบบติดตาม 2 หน้าต่างอิสระ (Dual Window Handle Tracker V4)")
    print(f"   เป้าหมาย: มาโคร '{selected_macro_name}' (แถวที่ {selected_row})")
    print("="*65)

    # --------------------------------------------------------------------------
    # สเต็ปที่ 1 & 2: ทำงานกับหน้าต่างหลัก "MuMuPlayer"
    # --------------------------------------------------------------------------
    print("\n🖥️ [เฟส 1] ดึงโฟกัสหน้าต่างหลัก MuMu Player...")
    main_win, main_region = get_specific_window(["MuMuPlayer", "MuMuNxDevice", "NemuPlayer"])

    # 1. กด 3 จุดขวาบน บนหน้าต่างหลัก MuMu
    print("\n📍 [สเต็ป 1/3] ค้นหาปุ่ม 3 จุดขวาบน ในหน้าต่างหลัก...")
    pos_1 = find_template_in_region(THREE_DOTS_IMG, region=main_region, threshold=0.60)
    if not pos_1:
        pos_1 = find_template_in_region(THREE_DOTS_IMG, region=None, threshold=0.55)

    if not pos_1:
        print("❌ ไม่พบปุ่ม 3 จุดขวาบน บนหน้าต่างหลัก MuMu")
        return False

    print(f"👉 คลิกปุ่ม 3 จุดขวาบน ที่พิกัด ({pos_1[0]}, {pos_1[1]})")
    pyautogui.click(pos_1[0], pos_1[1])
    time.sleep(1.2)

    # 2. กดเมนู Operation Recorder
    print("\n📍 [สเต็ป 2/3] ค้นหาเมนู Operation Recorder ในหน้าต่างหลัก...")
    pos_2 = find_template_in_region(OP_RECORDER_IMG, region=main_region, threshold=0.60)
    if not pos_2:
        pos_2 = find_template_in_region(OP_RECORDER_IMG, region=None, threshold=0.55)

    if not pos_2:
        print("❌ ไม่พบเมนู Operation Recorder")
        return False

    print(f"👉 คลิกเมนู Operation Recorder ที่พิกัด ({pos_2[0]}, {pos_2[1]})")
    pyautogui.click(pos_2[0], pos_2[1])
    time.sleep(2.0) # รอหน้าต่าง Operation Recorder เด้งขึ้นมาเป็นหน้าต่างย่อยแยกต่างหาก

    # --------------------------------------------------------------------------
    # สเต็ปที่ 3: ทำงานกับหน้าต่างย่อย "Operation Recorder" โดยเฉพาะ
    # ไม่สนใจว่าหน้าต่างย่อยนี้จะถูกลากไปวางไว้ตำแหน่งไหนบนหน้าจอ!
    # --------------------------------------------------------------------------
    print("\n🪟 [เฟส 2] ค้นหาและดึงโฟกัสหน้าต่างย่อย 'Operation Recorder'...")
    rec_win, rec_region = get_specific_window(["Operation Recorder", "บันทึกการทำงาน"])

    if not rec_win:
        print("⚠️ ไม่พบหน้าต่างย่อย Operation Recorder โดยแยก Handle จะสแกนค้นหาจากโซนหลักเดิมแทน")
        rec_region = main_region

    print(f"\n📍 [สเต็ป 3/3] ค้นหามาโคร '{selected_macro_name}' ภายในหน้าต่าง Operation Recorder...")
    target_y = None

    if selected_macro_name in MACRO_TEMPLATES:
        macro_match = find_template_in_region(MACRO_TEMPLATES[selected_macro_name], region=rec_region, threshold=0.60)
        if not macro_match:
            macro_match = find_template_in_region(MACRO_TEMPLATES[selected_macro_name], region=None, threshold=0.55)

        if macro_match:
            target_y = macro_match[1]
            print(f"🎯 ล็อกเป้าระดับแนวตั้ง Y = {target_y} จากรูปชื่อมาโคร '{selected_macro_name}'")

    # หากหาชื่อไม่เจอ คำนวณจากหัวหน้าต่าง Operation Recorder
    if target_y is None:
        header_match = find_template_in_region(OP_HEADER_IMG, region=rec_region, threshold=0.60)
        if not header_match:
            header_match = find_template_in_region(OP_HEADER_IMG, region=None, threshold=0.55)

        if header_match:
            win_y = header_match[1]
            scale = header_match[4]
            target_y = int(win_y + (65 * scale) + (selected_row - 1) * (72 * scale))
            print(f"🎯 คำนวณความสูงแถวที่ {selected_row} จากหัวหน้าต่าง ยอด Y = {target_y}")

    if target_y is None:
        print("❌ ไม่สามารถระบุพิกัด Y ของมาโครในหน้าต่าง Operation Recorder ได้")
        return False

    # ค้นหาปุ่ม Play สีฟ้า ▶ เฉพาะภายในหน้าต่าง Operation Recorder
    play_match = find_template_in_region(PLAY_BTN_IMG, region=rec_region, threshold=0.55)
    if not play_match:
        play_match = find_template_in_region(PLAY_BTN_IMG, region=None, threshold=0.50)

    if play_match:
        final_x = play_match[0]
        final_y = target_y
        print(f"\n🎯 [กำลังคลิก] เลื่อนเมาส์ไปกดปุ่ม Play ที่พิกัดจริงบนจอ ({final_x}, {final_y})...")
        pyautogui.moveTo(final_x, final_y, duration=0.4)
        pyautogui.click(final_x, final_x if False else final_y) # Click (final_x, final_y)
        print("🎉 ดำเนินการกดรันมาโครสำเร็จเรียบร้อยแล้ว!")
        return True
    else:
        print("❌ ไม่พบปุ่ม Play ในหน้าต่าง Operation Recorder")
        return False


def main():
    print("="*65)
    print("   🚀 MuMu Player Dual Window Tracker V4 (Motion-Proof)")
    print("="*65)
    print("ระบบแก้ปัญหาเมื่อขยับทั้งหน้าต่าง MuMu และหน้าต่าง Operation Recorder:")
    print(" 1. แยกดึง Window Handle ของหน้าต่างหลัก และหน้าต่างย่อย Operation Recorder")
    print(" 2. ล็อกขอบเขตการค้นหาแยกจากกันอย่างอิสระ ลากขยับไปวางไว้คนละจอก็กดถูก 100%")
    print("="*65)

    macro_names = list(MACRO_TEMPLATES.keys())

    print("\nเลือกมาโครที่ต้องการรัน:")
    for idx, name in enumerate(macro_names, 1):
        print(f" [{idx}] {name}")

    try:
        user_choice = input("\nกรอกหมายเลข (1-4) หรือพิมพ์ชื่อมาโคร [ค่าเริ่มต้น = 3: AutoFarmMoneyEp1]: ").strip()
        if user_choice.isdigit() and 1 <= int(user_choice) <= len(macro_names):
            row_idx = int(user_choice)
            macro_name = macro_names[row_idx - 1]
        elif user_choice in MACRO_TEMPLATES:
            macro_name = user_choice
            row_idx = macro_names.index(user_choice) + 1
        else:
            row_idx = 3
            macro_name = "AutoFarmMoneyEp1"
    except KeyboardInterrupt:
        print("\nยกเลิกการทำงาน")
        sys.exit(0)

    print(f"\nคุณเลือก: {macro_name} (แถวที่ {row_idx})")
    print("⏳ เริ่มทำงานใน 3 วินาที...")
    for i in range(3, 0, -1):
        print(f"   {i}...")
        time.sleep(1)

    run_dual_window_automation(selected_macro_name=macro_name, selected_row=row_idx)


if __name__ == "__main__":
    main()
