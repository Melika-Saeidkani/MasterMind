import json
import os
import random
from tkinter import (
    Tk, Toplevel, Frame, Label, Entry, Button, Menu, Canvas, Text,
    messagebox
)
from tkinter.ttk import Combobox, Progressbar, Style

try:
    import winsound
except ImportError:
    winsound = None

LEADERBOARD_FILE = "leaderboard.json"
DATA_DIR = "data"
TXT_RECORDS_FILE = os.path.join(DATA_DIR, "game_records.txt")
MAX_HEARTS_CAP = 5

# نشانگرهای جهت‌دهی برای جلوگیری از به‌هم‌ریختگی متن فارسی کنار انگلیسی، عدد و علائم نگارشی
RLM = "\u200f"
RLE = "\u202b"
PDF = "\u202c"


def fa(text: str) -> str:
    """قفل کردن جهت راست‌به‌چپ برای خط‌های فارسی حاوی انگلیسی، عدد یا علائم نگارشی."""
    lines = text.splitlines()
    return "\n".join(f"{RLE}{RLM}{line}{PDF}" for line in lines)


# پالت رنگ زیبا، زنده و چشم‌نواز
BG_MAIN = "#0e1525"
BG_CARD = "#182238"
BG_INPUT = "#22304d"
BORDER_COLOR = "#2e4166"
TEXT_MAIN = "#f8fafc"
TEXT_MUTED = "#9fb0c7"

BTN_START = "#16a34a"
BTN_START_HOVER = "#15803d"
BTN_GUESS = "#4f46e5"
BTN_GUESS_HOVER = "#4338ca"
BTN_HEART = "#0284c7"
BTN_HEART_HOVER = "#0369a1"
BTN_STOP = "#dc2626"
BTN_STOP_HOVER = "#b91c1c"
BTN_NEUTRAL = "#334155"
BTN_NEUTRAL_HOVER = "#475569"

RESULT_GREEN = "#22c55e"
RESULT_YELLOW = "#eab308"
RESULT_RED = "#ef4444"

window = Tk()
window.title("Master Mind")
window.geometry("600x630")
window.configure(bg=BG_MAIN)

style = Style(window)
style.theme_use("clam")
style.configure(
    "Vibrant.Horizontal.TProgressbar",
    troughcolor=BG_INPUT,
    background=BTN_START,
    bordercolor=BORDER_COLOR,
    lightcolor=BTN_START,
    darkcolor=BTN_START,
    thickness=10
)
style.configure(
    "Vibrant.TCombobox",
    fieldbackground=BG_INPUT,
    background=BG_CARD,
    foreground=TEXT_MAIN,
    arrowcolor=TEXT_MAIN,
    bordercolor=BORDER_COLOR
)

window.grid_columnconfigure(0, weight=1)
window.grid_columnconfigure(1, weight=1)
window.grid_columnconfigure(2, weight=1)

time_left = 60
timer_running = False
game_paused = False
pause_popup = None
digit_entries = []
secret_digits = []
max_attempts = 5
attempts_left = 5
guess_row_counter = 0

current_player = ""
hearts_left = 3
round_start_hearts = 3
revealed_indices = set()


# ===================== توابع صدا و مدیریت خطا =====================
def play_lose_sound():
    """پخش صدای هشدار/باخت با مدیریت خطا در صورت نبود winsound."""
    if winsound is None:
        return
    try:
        winsound.MessageBeep(winsound.MB_ICONHAND)
    except Exception as exc:
        print(f"Error playing sound: {exc}")


# ===================== توابع رکورد، امتیاز و قلب بازیکن =====================
def load_records():
    """خواندن رکوردهای ذخیره‌شده از فایل JSON با مدیریت خطا."""
    if not os.path.exists(LEADERBOARD_FILE):
        return []
    try:
        with open(LEADERBOARD_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            if isinstance(data, list):
                return data
    except (OSError, json.JSONDecodeError, TypeError) as exc:
        print(f"Error loading records: {exc}")
    return []


def write_records(records):
    """ذخیره لیست رکوردها در فایل JSON با مدیریت خطا."""
    try:
        with open(LEADERBOARD_FILE, "w", encoding="utf-8") as file:
            json.dump(records, file, ensure_ascii=False, indent=2)
    except OSError as exc:
        print(f"Error writing JSON records: {exc}")


def is_existing_username(candidate_name: str) -> bool:
    """بررسی اینکه آیا این نام کاربری قبلاً در رکوردها ثبت شده است یا نه."""
    clean_candidate = candidate_name.strip().lower()
    if not clean_candidate:
        return False

    records = load_records()
    for rec in records:
        existing_name = str(rec.get("name", "")).strip().lower()
        if existing_name == clean_candidate:
            return True

    if os.path.exists(TXT_RECORDS_FILE):
        try:
            with open(TXT_RECORDS_FILE, mode="r", encoding="utf-8") as file:
                for line in file:
                    line = line.strip()
                    if not line:
                        continue
                    first_col = line.split(",")[0].strip().lower()
                    if first_col == clean_candidate:
                        return True
        except OSError as exc:
            print(f"Error reading text records: {exc}")

    return False


def ask_and_save_txt_record(player_name, level_name, score, hearts, remaining_time):
    """پرسش از کاربر و ذخیره رکورد در فایل متنی همراه با مدیریت خطا."""
    want_save = messagebox.askyesno(
        fa("ثبت رکورد"),
        fa("آیا دوست دارید رکورد شما در برنامه ذخیره شود؟")
    )
    if not want_save:
        return False

    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(TXT_RECORDS_FILE, mode="a", encoding="utf-8") as file:
            file.write(f"\n{player_name},{level_name},{score},{hearts},{remaining_time}")
        print("Data Saved!")
        return True
    except OSError as exc:
        print(f"Error saving record: {exc}")
        messagebox.showwarning(
            fa("خطای ذخیره‌سازی"),
            fa("امکان ذخیره رکورد در فایل وجود نداشت.")
        )
        return False


def get_player_saved_hearts(player_name):
    """بازگرداندن تعداد قلب ذخیره‌شده برای بازیکن مشخص (پیش‌فرض 3 برای بازیکن جدید)."""
    records = load_records()
    for rec in records:
        if rec.get("name") == player_name and "hearts" in rec:
            try:
                return int(rec["hearts"])
            except (ValueError, TypeError):
                return 3
    return 3


def update_player_state(player_name, level_name, score_delta, remaining_hearts, remaining_time):
    """به‌روزرسانی یا افزودن رکورد بازیکن همراه با قلب‌های باقی‌مانده او."""
    records = load_records()
    found = False

    for rec in records:
        if rec.get("name") == player_name:
            rec["score"] = int(rec.get("score", 0)) + int(score_delta)
            rec["hearts"] = int(remaining_hearts)
            rec["level"] = level_name
            rec["time_left"] = remaining_time
            found = True
            break

    if not found:
        records.append({
            "name": player_name,
            "level": level_name,
            "score": int(score_delta),
            "hearts": int(remaining_hearts),
            "time_left": remaining_time
        })

    records.sort(key=lambda item: item.get("score", 0), reverse=True)
    records = records[:15]
    write_records(records)


def calculate_win_score(level_name, remaining_time, remaining_attempts, used_hearts):
    """محاسبه امتیاز برد با مدیریت خطای تبدیل عدد و تقسیم."""
    try:
        match level_name:
            case "Easy":
                base = 100
            case "Medium":
                base = 200
            case "Hard":
                base = 300
            case _:
                base = 100

        rem_t = int(remaining_time)
        rem_a = int(remaining_attempts)
        used_h = int(used_hearts)
        divisor = max(1, max_attempts)
        attempt_bonus = int((rem_a / divisor) * 50)

        total = base + (rem_t * 2) + attempt_bonus - (used_h * 25)
        return max(total, 10)
    except (ValueError, TypeError, ZeroDivisionError) as exc:
        print(f"Error calculating score: {exc}")
        return 10


def refresh_level_combobox_state():
    """فقط وقتی بازی شروع نشده و در حال اجرا/توقف نیست اجازه تغییر لول می‌دهد."""
    if timer_running or game_paused:
        level_combobox.config(state="disabled")
    else:
        level_combobox.config(state="readonly")


def apply_player_name(name):
    """ثبت نام بازیکن و بارگذاری قلب‌های باقی‌مانده او."""
    global current_player, hearts_left
    current_player = name.strip()
    hearts_left = get_player_saved_hearts(current_player)
    player_label.config(text=fa(f"بازیکن: {current_player}"), fg=TEXT_MAIN)
    refresh_hearts_ui()


def ask_player_name_modal():
    """پنجره ورود نام کاربر؛ در صورت وجود نام قبلی می‌پرسد آیا خود کاربر است یا خیر."""
    name_win = Toplevel(window)
    name_win.title(fa("ورود نام بازیکن"))
    name_win.geometry("380x210")
    name_win.configure(bg=BG_MAIN)
    name_win.resizable(False, False)
    name_win.transient(window)
    name_win.grab_set()

    card = Frame(name_win, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1, padx=16, pady=14)
    card.pack(fill="both", expand=True, padx=14, pady=14)

    Label(
        card,
        text=fa("نام بازیکن را وارد کنید"),
        bg=BG_CARD,
        fg=TEXT_MAIN,
        font=("Tahoma", 11, "bold")
    ).pack(pady=(0, 8))

    name_entry = Entry(
        card,
        width=26,
        justify="center",
        bg=BG_INPUT,
        fg=TEXT_MAIN,
        insertbackground=TEXT_MAIN,
        relief="flat",
        font=("Tahoma", 11)
    )
    name_entry.pack(pady=4, ipady=4)
    name_entry.focus_set()

    error_lbl = Label(card, text="", bg=BG_CARD, fg=RESULT_RED, font=("Tahoma", 9))
    error_lbl.pack(pady=(4, 0))

    def submit_name(event=None):
        try:
            typed = str(name_entry.get()).strip()
            if not typed:
                error_lbl.config(text=fa("وارد کردن نام اجباری است."))
                name_entry.focus_set()
                return

            if is_existing_username(typed):
                is_me = messagebox.askyesno(
                    fa("نام کاربری موجود است"),
                    fa(f"این نام کاربری ({typed}) قبلاً وارد شده است؛ آیا این خودتان هستید؟"),
                    parent=name_win
                )
                if not is_me:
                    error_lbl.config(text=fa("لطفاً یک اسم دیگر وارد کنید."))
                    name_entry.delete(0, "end")
                    name_entry.focus_set()
                    return

            apply_player_name(typed)
            name_win.destroy()
        except Exception as exc:
            error_lbl.config(text=fa("خطا در ثبت نام کاربر."))
            print(f"Error submitting player name: {exc}")

    def block_close():
        error_lbl.config(text=fa("ابتدا نام خود را وارد کنید."))
        name_entry.focus_set()

    name_entry.bind("<Return>", submit_name)
    name_win.protocol("WM_DELETE_WINDOW", block_close)

    Button(
        card,
        text=fa("تایید"),
        bg=BTN_START,
        fg="white",
        activebackground=BTN_START_HOVER,
        activeforeground="white",
        relief="flat",
        bd=0,
        cursor="hand2",
        font=("Tahoma", 10, "bold"),
        width=14,
        pady=5,
        command=submit_name
    ).pack(pady=(8, 0))

    window.wait_window(name_win)


# ===================== آدمک واکنش‌گر و سیستم قلب =====================
def draw_stickman(seconds):
    """کشیدن آدمک با Canvas در سه بازه زمانی: 60..31، 30..11 و 10..0."""
    stickman_canvas.delete("all")

    if seconds >= 31:
        col = RESULT_GREEN
        mode = "happy"
    elif seconds >= 11:
        col = RESULT_YELLOW
        mode = "poker"
    else:
        col = RESULT_RED
        mode = "sad"

    stickman_canvas.create_oval(32, 6, 78, 52, outline=col, width=2.5)
    stickman_canvas.create_oval(43, 19, 48, 24, fill=col, outline=col)
    stickman_canvas.create_oval(62, 19, 67, 24, fill=col, outline=col)

    match mode:
        case "happy":
            stickman_canvas.create_arc(42, 24, 68, 42, start=200, extent=140, style="arc", outline=col, width=2)
        case "poker":
            stickman_canvas.create_line(44, 36, 66, 36, fill=col, width=2)
        case "sad":
            stickman_canvas.create_arc(42, 31, 68, 48, start=20, extent=140, style="arc", outline=col, width=2)

    stickman_canvas.create_line(55, 52, 55, 84, fill=col, width=2.5)

    match mode:
        case "happy":
            stickman_canvas.create_line(55, 62, 32, 48, fill=col, width=2.5)
            stickman_canvas.create_line(55, 62, 78, 48, fill=col, width=2.5)
        case "poker":
            stickman_canvas.create_line(55, 62, 34, 64, fill=col, width=2.5)
            stickman_canvas.create_line(55, 62, 76, 64, fill=col, width=2.5)
        case "sad":
            stickman_canvas.create_line(55, 62, 35, 76, fill=col, width=2.5)
            stickman_canvas.create_line(55, 62, 75, 76, fill=col, width=2.5)

    stickman_canvas.create_line(55, 84, 38, 105, fill=col, width=2.5)
    stickman_canvas.create_line(55, 84, 72, 105, fill=col, width=2.5)


def refresh_hearts_ui():
    """به‌روزرسانی نمایش تعداد قلب‌ها و وضعیت دکمه راهنمای رقم."""
    hearts_label.config(text=fa(f"قلب‌ها: {hearts_left}"))

    if timer_running and hearts_left > 0 and len(revealed_indices) < len(digit_entries):
        heart_button.config(
            state="normal",
            bg=BTN_HEART,
            fg="white",
            activebackground=BTN_HEART_HOVER,
            activeforeground="white"
        )
    else:
        heart_button.config(state="disabled", bg=BG_INPUT, fg=TEXT_MUTED)


def use_heart_button_clicked():
    """کم کردن ۱ قلب و نمایش یکی از ارقام درست عدد مخفی."""
    global hearts_left

    if not timer_running or hearts_left <= 0:
        return

    hidden_indexes = [i for i in range(len(secret_digits)) if i not in revealed_indices]
    if not hidden_indexes:
        messagebox.showinfo(fa("راهنما"), fa("همه ارقام قبلاً نمایش داده شده‌اند."))
        return

    chosen_idx = random.choice(hidden_indexes)
    revealed_indices.add(chosen_idx)
    hearts_left -= 1

    digit_value = secret_digits[chosen_idx]
    hint_label.config(text=fa(f"رقم جایگاه {chosen_idx + 1}: {digit_value}"), fg=RESULT_GREEN)
    refresh_hearts_ui()


# ===================== ورودی و منطق بازی =====================
def only_one_digit(proposed_value):
    """فقط اجازه می‌دهد باکس خالی باشد یا دقیقاً شامل یک رقم (0 تا 9) باشد."""
    if proposed_value == "":
        return True
    if len(proposed_value) == 1 and proposed_value.isdigit():
        return True
    return False


vcmd = (window.register(only_one_digit), "%P")


def on_digit_typed(event, index):
    """وقتی یک رقم وارد شد، فوکوس را خودکار به باکس بعدی می‌برد."""
    current_value = digit_entries[index].get()
    if current_value.isdigit() and index + 1 < len(digit_entries):
        digit_entries[index + 1].focus_set()


def set_entries_state(state_name):
    """تغییر وضعیت همه باکس‌های ورودی به 'normal' یا 'disabled'."""
    for box in digit_entries:
        box.config(state=state_name)


def create_digit_boxes(count):
    """پاک کردن خانه‌های قبلی و ساخت خانه‌های جدید داخل entries_frame."""
    global digit_entries

    for box in digit_entries:
        box.destroy()
    digit_entries = []

    current_state = "normal" if timer_running else "disabled"

    for i in range(count):
        entry = Entry(
            entries_frame,
            width=4,
            justify="center",
            bg=BG_INPUT,
            fg=TEXT_MAIN,
            disabledbackground=BG_CARD,
            disabledforeground=TEXT_MUTED,
            insertbackground=TEXT_MAIN,
            relief="flat",
            font=("Consolas", 16, "bold"),
            state=current_state,
            validate="key",
            validatecommand=vcmd
        )
        entry.grid(row=0, column=i, padx=6, ipady=6)
        entry.bind("<KeyRelease>", lambda event, idx=i: on_digit_typed(event, idx))
        digit_entries.append(entry)


def clear_history():
    """پاک کردن نتایج حدس‌های قبلی."""
    global guess_row_counter
    guess_row_counter = 0
    for child in history_frame.winfo_children():
        child.destroy()


def generate_secret(count):
    """تولید عدد تصادفی به تعداد ارقام سطح انتخابی."""
    return [str(random.randint(0, 9)) for _ in range(count)]


def close_pause_popup():
    """بستن امن پنجره توقف در صورت باز بودن."""
    global pause_popup
    if pause_popup is not None and pause_popup.winfo_exists():
        pause_popup.destroy()
    pause_popup = None


def reset_to_ready_state():
    """بازگرداندن بازی به وضعیت اولیه آماده برای شروع (بدون استارت خودکار)."""
    global time_left, timer_running, game_paused, secret_digits, attempts_left, revealed_indices

    close_pause_popup()
    clear_history()
    timer_running = False
    game_paused = False
    secret_digits = []
    revealed_indices = set()

    time_left = 60
    attempts_left = max_attempts

    timer_label.config(text=fa(f"زمان: {time_left}"))
    guess_label.config(text=fa(f"حدس: {attempts_left}"))
    progress_bar["value"] = time_left
    hint_label.config(text=fa("راهنمای رقم: هنوز استفاده نشده"), fg=TEXT_MUTED)
    draw_stickman(time_left)

    for box in digit_entries:
        if box.cget("state") == "disabled":
            box.config(state="normal")
        box.delete(0, "end")
    set_entries_state("disabled")

    guess_button.grid_remove()
    start_button.config(
        text="Start",
        bg=BTN_START,
        fg="white",
        activebackground=BTN_START_HOVER,
        activeforeground="white"
    )
    refresh_level_combobox_state()
    refresh_hearts_ui()


def continue_paused_game():
    """ادامه بازی با همان زمان، حدس‌ها و شرایط قبلی."""
    global timer_running, game_paused

    close_pause_popup()
    game_paused = False
    timer_running = True
    refresh_level_combobox_state()
    timer_label.config(text=fa(f"زمان: {time_left}"))
    progress_bar["value"] = time_left
    draw_stickman(time_left)
    set_entries_state("normal")
    refresh_hearts_ui()
    start_button.config(
        text="Stop",
        bg=BTN_STOP,
        fg="white",
        activebackground=BTN_STOP_HOVER,
        activeforeground="white"
    )
    guess_button.grid(row=6, column=1, pady=(0, 10), padx=10, sticky="ew")

    if digit_entries:
        digit_entries[0].focus_set()

    window.after(1000, update_timer)


def restart_from_pause_popup():
    """بازگشت به صفحه اولیه آماده شروع بدون شروع فوری بازی."""
    reset_to_ready_state()


def open_pause_popup():
    """باز کردن پنجره توقف با دو دکمه ادامه بازی و شروع مجدد."""
    global pause_popup

    if pause_popup is not None and pause_popup.winfo_exists():
        pause_popup.focus_set()
        return

    pause_popup = Toplevel(window)
    pause_popup.title(fa("بازی متوقف شد"))
    pause_popup.geometry("360x190")
    pause_popup.configure(bg=BG_MAIN)
    pause_popup.resizable(False, False)
    pause_popup.transient(window)
    pause_popup.grab_set()
    pause_popup.protocol("WM_DELETE_WINDOW", continue_paused_game)

    card = Frame(pause_popup, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1, padx=14, pady=14)
    card.pack(fill="both", expand=True, padx=14, pady=14)

    Label(
        card,
        text=fa("بازی متوقف شده است"),
        bg=BG_CARD,
        fg=TEXT_MAIN,
        font=("Tahoma", 12, "bold")
    ).pack(pady=(0, 6))

    Label(
        card,
        text=fa(f"زمان باقی‌مانده: {time_left}  |  حدس باقی‌مانده: {attempts_left}"),
        bg=BG_CARD,
        fg=TEXT_MUTED,
        font=("Tahoma", 9)
    ).pack()

    btns_frame = Frame(card, bg=BG_CARD)
    btns_frame.pack(pady=(16, 0))

    Button(
        btns_frame,
        text=fa("ادامه بازی"),
        bg=BTN_START,
        fg="white",
        activebackground=BTN_START_HOVER,
        activeforeground="white",
        relief="flat",
        bd=0,
        cursor="hand2",
        font=("Tahoma", 10, "bold"),
        width=12,
        pady=6,
        command=continue_paused_game
    ).pack(side="left", padx=6)

    Button(
        btns_frame,
        text=fa("شروع مجدد"),
        bg=BTN_GUESS,
        fg="white",
        activebackground=BTN_GUESS_HOVER,
        activeforeground="white",
        relief="flat",
        bd=0,
        cursor="hand2",
        font=("Tahoma", 10, "bold"),
        width=12,
        pady=6,
        command=restart_from_pause_popup
    ).pack(side="left", padx=6)


def show_lose_popup(reason, secret_text):
    """نمایش پنجره شکیل باخت همراه با عدد مخفی و دکمه شروع مجدد."""
    lose_win = Toplevel(window)
    lose_win.title(fa("پایان بازی - باخت"))
    lose_win.geometry("380x245")
    lose_win.configure(bg=BG_MAIN)
    lose_win.resizable(False, False)
    lose_win.transient(window)
    lose_win.grab_set()

    card = Frame(lose_win, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1, padx=14, pady=14)
    card.pack(fill="both", expand=True, padx=14, pady=14)

    Label(
        card,
        text=fa("متأسفانه باختید!"),
        bg=BG_CARD,
        fg=RESULT_RED,
        font=("Tahoma", 13, "bold")
    ).pack(pady=(0, 6))

    Label(
        card,
        text=fa(reason),
        bg=BG_CARD,
        fg=TEXT_MAIN,
        font=("Tahoma", 10)
    ).pack(pady=2)

    Label(
        card,
        text=fa("عدد مخفی این بود:"),
        bg=BG_CARD,
        fg=TEXT_MUTED,
        font=("Tahoma", 10, "bold")
    ).pack(pady=(10, 6))

    secret_box_frame = Frame(card, bg=BG_CARD)
    secret_box_frame.pack()

    for ch in secret_text:
        Label(
            secret_box_frame,
            text=ch,
            bg=BG_INPUT,
            fg=TEXT_MAIN,
            font=("Consolas", 13, "bold"),
            width=3,
            pady=5
        ).pack(side="left", padx=3)

    btns_frame = Frame(card, bg=BG_CARD)
    btns_frame.pack(pady=(16, 0))

    def replay_ready():
        lose_win.destroy()
        reset_to_ready_state()

    Button(
        btns_frame,
        text=fa("شروع مجدد"),
        bg=BTN_START,
        fg="white",
        activebackground=BTN_START_HOVER,
        activeforeground="white",
        relief="flat",
        bd=0,
        cursor="hand2",
        font=("Tahoma", 10, "bold"),
        width=12,
        pady=5,
        command=replay_ready
    ).pack(side="left", padx=6)

    Button(
        btns_frame,
        text=fa("بستن"),
        bg=BTN_NEUTRAL,
        fg="white",
        activebackground=BTN_NEUTRAL_HOVER,
        activeforeground="white",
        relief="flat",
        bd=0,
        cursor="hand2",
        font=("Tahoma", 10),
        width=10,
        pady=5,
        command=lose_win.destroy
    ).pack(side="left", padx=6)


def end_game(won, message):
    """پایان بازی، پرسش برای ذخیره رکورد و به‌روزرسانی وضعیت بازیکن."""
    global timer_running, game_paused, hearts_left

    timer_running = False
    game_paused = False
    refresh_level_combobox_state()
    close_pause_popup()
    guess_button.grid_remove()
    start_button.config(
        text="Start",
        bg=BTN_START,
        fg="white",
        activebackground=BTN_START_HOVER,
        activeforeground="white"
    )
    set_entries_state("disabled")

    secret_text = "".join(secret_digits)
    level_name = level_combobox.get()
    player_name = current_player if current_player else "بازیکن"

    if won:
        used_hearts = max(0, round_start_hearts - hearts_left)
        earned_score = calculate_win_score(level_name, time_left, attempts_left, used_hearts)

        bonus_hearts = earned_score // 100
        hearts_left = min(MAX_HEARTS_CAP, hearts_left + bonus_hearts)
        refresh_hearts_ui()

        saved_txt = ask_and_save_txt_record(player_name, level_name, earned_score, hearts_left, time_left)
        if saved_txt:
            update_player_state(player_name, level_name, earned_score, hearts_left, time_left)

        save_status = "ذخیره شد" if saved_txt else "ذخیره نشد"
        messagebox.showinfo(
            fa("نتیجه بازی - برد"),
            fa(
                f"{message}\n"
                f"بازیکن: {player_name}\n"
                f"عدد مخفی: {secret_text}\n"
                f"امتیاز این دست: {earned_score}\n"
                f"قلب جایزه بابت امتیاز: +{bonus_hearts}\n"
                f"قلب‌های باقی‌مانده: {hearts_left}\n"
                f"وضعیت ثبت رکورد: {save_status}"
            )
        )
    else:
        ask_and_save_txt_record(player_name, level_name, 0, hearts_left, time_left)
        refresh_hearts_ui()
        play_lose_sound()
        show_lose_popup(message, secret_text)


def update_timer():
    """هر ۱ ثانیه زمان را کم می‌کند و نوار پیشرفت و آدمک را به‌روز می‌کند."""
    global time_left, timer_running

    if not timer_running:
        return

    if time_left > 0:
        time_left -= 1
        timer_label.config(text=fa(f"زمان: {time_left}"))
        progress_bar["value"] = time_left
        draw_stickman(time_left)
        window.after(1000, update_timer)
    else:
        timer_label.config(text=fa("زمان: 0"))
        draw_stickman(0)
        end_game(False, "زمان ۶۰ ثانیه‌ای شما تمام شد")


def start_game_fresh():
    """شروع یک دست بازی جدید با شرایط اولیه و حفظ قلب‌های بازیکن."""
    global time_left, timer_running, game_paused, secret_digits, attempts_left
    global hearts_left, round_start_hearts, revealed_indices

    close_pause_popup()
    clear_history()
    secret_digits = generate_secret(len(digit_entries))
    attempts_left = max_attempts
    guess_label.config(text=fa(f"حدس: {attempts_left}"))

    if hearts_left < 0:
        hearts_left = get_player_saved_hearts(current_player)
    round_start_hearts = hearts_left
    revealed_indices = set()
    hint_label.config(text=fa("راهنمای رقم: هنوز استفاده نشده"), fg=TEXT_MUTED)

    time_left = 60
    game_paused = False
    timer_running = True
    refresh_level_combobox_state()
    timer_label.config(text=fa(f"زمان: {time_left}"))
    progress_bar["value"] = time_left
    draw_stickman(time_left)

    set_entries_state("normal")
    refresh_hearts_ui()
    start_button.config(
        text="Stop",
        bg=BTN_STOP,
        fg="white",
        activebackground=BTN_STOP_HOVER,
        activeforeground="white"
    )
    guess_button.grid(row=6, column=1, pady=(0, 10), padx=10, sticky="ew")

    if digit_entries:
        digit_entries[0].focus_set()

    window.after(1000, update_timer)


def start_button_clicked():
    """مدیریت شروع، توقف و بازگشت از حالت توقف با match / case."""
    global timer_running, game_paused

    match start_button.cget("text"):
        case "Start":
            if game_paused:
                open_pause_popup()
            else:
                start_game_fresh()

        case "Stop":
            timer_running = False
            game_paused = True
            refresh_level_combobox_state()
            set_entries_state("disabled")
            refresh_hearts_ui()
            start_button.config(
                text="Start",
                bg=BTN_START,
                fg="white",
                activebackground=BTN_START_HOVER,
                activeforeground="white"
            )
            guess_button.grid_remove()
            open_pause_popup()


def evaluate_guess(guess_list):
    """بررسی هر رقم حدس و برگرداندن رنگ‌های green، yellow و red."""
    colors = ["red"] * len(secret_digits)
    remaining_secret = list(secret_digits)

    for i in range(len(secret_digits)):
        if guess_list[i] == secret_digits[i]:
            colors[i] = "green"
            remaining_secret[i] = None

    for i in range(len(secret_digits)):
        if colors[i] != "green" and guess_list[i] in remaining_secret:
            colors[i] = "yellow"
            idx = remaining_secret.index(guess_list[i])
            remaining_secret[idx] = None

    return colors


def show_guess_result(guess_list, colors):
    """نمایش یک ردیف از ارقام حدس‌شده با رنگ‌های متناظر."""
    global guess_row_counter
    guess_row_counter += 1

    row_frame = Frame(history_frame, bg=BG_CARD)
    row_frame.pack(pady=3)

    Label(
        row_frame,
        text=f"{guess_row_counter}",
        bg=BG_CARD,
        fg=TEXT_MUTED,
        font=("Tahoma", 9, "bold"),
        width=4
    ).pack(side="left")

    bg_colors = {
        "green": (RESULT_GREEN, BG_MAIN, "درست"),
        "yellow": (RESULT_YELLOW, BG_MAIN, "جایگاه غلط"),
        "red": (RESULT_RED, "white", "نادرست"),
    }

    for digit, col in zip(guess_list, colors):
        bg_hex, fg_hex, desc = bg_colors[col]
        lbl = Label(
            row_frame,
            text=fa(f"{digit} - {desc}"),
            bg=bg_hex,
            fg=fg_hex,
            font=("Tahoma", 8, "bold"),
            padx=7,
            pady=3
        )
        lbl.pack(side="left", padx=2)


def guess_button_clicked():
    """خواندن ارقام واردشده، بررسی آن‌ها و کم کردن تعداد حدس."""
    global attempts_left

    if not timer_running:
        return

    guess_list = [box.get().strip() for box in digit_entries]

    if any(ch == "" or not ch.isdigit() for ch in guess_list):
        messagebox.showwarning(fa("خطای ورودی"), fa("لطفاً در هر خانه فقط یک رقم 0 تا 9 وارد کنید."))
        return

    colors = evaluate_guess(guess_list)
    show_guess_result(guess_list, colors)

    for box in digit_entries:
        box.delete(0, "end")

    if digit_entries:
        digit_entries[0].focus_set()

    if all(c == "green" for c in colors):
        end_game(True, "آفرین! عدد مخفی را درست حدس زدید")
        return

    attempts_left -= 1
    guess_label.config(text=fa(f"حدس: {attempts_left}"))

    if attempts_left <= 0:
        end_game(False, "تعداد حدس‌های شما تمام شد")


# ===================== منوی بالا (بازیکن، راهنما و رکوردها) =====================
def open_help_window():
    """باز کردن پنجره راهنمای قوانین بازی با نمایش مرتب و بدون به‌هم‌ریختگی."""
    help_win = Toplevel(window)
    help_win.title(fa("راهنمای بازی"))
    help_win.geometry("540x560")
    help_win.configure(bg=BG_MAIN)
    help_win.resizable(False, False)

    card = Frame(
        help_win,
        bg=BG_CARD,
        highlightbackground=BORDER_COLOR,
        highlightthickness=1,
        padx=14,
        pady=12
    )
    card.pack(fill="both", expand=True, padx=14, pady=14)

    Label(
        card,
        text=fa("راهنمای قوانین بازی Master Mind"),
        bg=BG_CARD,
        fg=TEXT_MAIN,
        font=("Tahoma", 12, "bold")
    ).pack(pady=(0, 8))

    help_text_widget = Text(
        card,
        bg=BG_CARD,
        fg=TEXT_MAIN,
        relief="flat",
        bd=0,
        wrap="word",
        font=("Tahoma", 9),
        padx=6,
        pady=4,
        cursor="arrow"
    )
    help_text_widget.tag_configure(
        "rtl_line",
        justify="right",
        lmargin1=6,
        lmargin2=14,
        rmargin=6,
        spacing1=3,
        spacing2=2
    )
    help_text_widget.pack(fill="both", expand=True)

    help_lines = [
        "• هدف بازی: حدس زدن عدد تصادفی سیستم در 60 ثانیه.",
        "• تکرار ارقام: تکرار ارقام در عدد مخفی مجاز است.",
        "• سطوح دشواری (تغییر سطح فقط پیش از شروع بازی):",
        "   - Easy: عدد 3 رقمی | 5 حدس | 60 ثانیه",
        "   - Medium: عدد 4 رقمی | 7 حدس | 60 ثانیه",
        "   - Hard: عدد 5 رقمی | 10 حدس | 60 ثانیه",
        "• راهنمای رنگ‌ها:",
        "   - سبز (درست): رقم درست است و جایگاهش هم درست است.",
        "   - زرد (جایگاه غلط): رقم در عدد هست ولی جایگاهش درست نیست.",
        "   - قرمز (نادرست): رقم اصلاً در عدد مخفی وجود ندارد.",
        "• توقف و شروع مجدد: با Stop پنجره توقف باز می‌شود؛ با ادامه بازی همان دست را ادامه می‌دهید و با شروع مجدد به صفحه آماده شروع برمی‌گردید.",
        "• قلب‌ها: با 3 قلب شروع می‌کنید؛ هر قلب یک رقم مخفی را نشان می‌دهد و به ازای هر 100 امتیاز 1 قلب جایزه می‌گیرید.",
        "• امتیاز و رکورد: در پایان بازی از شما پرسیده می‌شود که آیا رکوردتان ذخیره شود یا نه."
    ]

    for idx, line in enumerate(help_lines):
        suffix = "\n" if idx < len(help_lines) - 1 else ""
        help_text_widget.insert("end", fa(line) + suffix, "rtl_line")

    help_text_widget.config(state="disabled")

    Button(
        card,
        text=fa("بستن"),
        bg=BTN_GUESS,
        fg="white",
        activebackground=BTN_GUESS_HOVER,
        activeforeground="white",
        relief="flat",
        bd=0,
        cursor="hand2",
        font=("Tahoma", 10, "bold"),
        width=12,
        pady=5,
        command=help_win.destroy
    ).pack(pady=(8, 0))


def open_leaderboard_window():
    """باز کردن پنجره جدول رکوردداران."""
    lb_win = Toplevel(window)
    lb_win.title(fa("رکوردداران"))
    lb_win.geometry("480x350")
    lb_win.configure(bg=BG_MAIN)
    lb_win.resizable(False, False)

    card = Frame(lb_win, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1, padx=14, pady=12)
    card.pack(fill="both", expand=True, padx=14, pady=14)

    Label(
        card,
        text=fa("جدول برترین رکوردها"),
        bg=BG_CARD,
        fg=TEXT_MAIN,
        font=("Tahoma", 12, "bold")
    ).pack(pady=(0, 8))

    records = load_records()
    if not records:
        Label(
            card,
            text=fa("هنوز رکوردی ثبت نشده است."),
            bg=BG_CARD,
            fg=TEXT_MUTED,
            font=("Tahoma", 10),
            pady=25
        ).pack()
    else:
        for idx, rec in enumerate(records, start=1):
            row_text = (
                f"{idx} - {rec['name']} | امتیاز: {rec['score']} | "
                f"قلب‌ها: {rec.get('hearts', 3)} | سطح: {rec['level']}"
            )
            Label(
                card,
                text=fa(row_text),
                bg=BG_INPUT,
                fg=TEXT_MAIN,
                font=("Tahoma", 9),
                anchor="e",
                padx=10,
                pady=4
            ).pack(fill="x", pady=2)

    Button(
        card,
        text=fa("بستن"),
        bg=BTN_GUESS,
        fg="white",
        activebackground=BTN_GUESS_HOVER,
        activeforeground="white",
        relief="flat",
        bd=0,
        cursor="hand2",
        font=("Tahoma", 10, "bold"),
        width=12,
        pady=5,
        command=lb_win.destroy
    ).pack(pady=(10, 0))


top_menu = Menu(window, bg=BG_CARD, fg=TEXT_MAIN)
top_menu.add_command(label=fa("تغییر بازیکن"), command=ask_player_name_modal)
top_menu.add_command(label=fa("راهنما"), command=open_help_window)
top_menu.add_command(label=fa("رکوردها"), command=open_leaderboard_window)
window.config(menu=top_menu)

# ===================== چیدمان ویجت‌ها با grid =====================
timer_label = Label(
    window,
    text=fa("زمان: 60"),
    bg=BG_CARD,
    fg=TEXT_MAIN,
    font=("Tahoma", 11, "bold"),
    padx=10,
    pady=6
)
timer_label.grid(row=0, column=0, pady=10, padx=10)

start_button = Button(
    window,
    text="Start",
    bg=BTN_START,
    fg="white",
    activebackground=BTN_START_HOVER,
    activeforeground="white",
    relief="flat",
    bd=0,
    cursor="hand2",
    font=("Tahoma", 10, "bold"),
    pady=6,
    command=start_button_clicked
)
start_button.grid(row=0, column=1, pady=10, padx=10, sticky="ew")

guess_label = Label(
    window,
    text=fa("حدس: 5"),
    bg=BG_CARD,
    fg=TEXT_MAIN,
    font=("Tahoma", 11, "bold"),
    padx=10,
    pady=6
)
guess_label.grid(row=0, column=2, pady=10, padx=10)

progress_bar = Progressbar(
    window,
    style="Vibrant.Horizontal.TProgressbar",
    maximum=60,
    value=60
)
progress_bar.grid(row=1, column=0, columnspan=3, pady=(0, 10), padx=12, sticky="ew")

stickman_frame = Frame(
    window,
    bg=BG_CARD,
    highlightbackground=BORDER_COLOR,
    highlightthickness=1,
    padx=12,
    pady=8
)
stickman_frame.grid(row=2, column=0, columnspan=3, pady=(0, 10))

stickman_canvas = Canvas(
    stickman_frame,
    width=110,
    height=112,
    bg=BG_INPUT,
    highlightthickness=0
)
stickman_canvas.pack()

player_label = Label(
    window,
    text=fa("بازیکن: ---"),
    bg=BG_CARD,
    fg=TEXT_MAIN,
    font=("Tahoma", 9, "bold"),
    padx=8,
    pady=5
)
player_label.grid(row=3, column=0, pady=(0, 8), padx=10)


def level_combobox_selected(event):
    """تنظیم تعداد حدس و تعداد خانه‌های ورودی با match / case وقتی بازی شروع نشده است."""
    global max_attempts, attempts_left

    if timer_running or game_paused:
        refresh_level_combobox_state()
        return

    current_level = level_combobox.get()

    match current_level:
        case "Easy":
            max_attempts = 5
            attempts_left = 5
            guess_label.config(text=fa("حدس: 5"))
            create_digit_boxes(3)
        case "Medium":
            max_attempts = 7
            attempts_left = 7
            guess_label.config(text=fa("حدس: 7"))
            create_digit_boxes(4)
        case "Hard":
            max_attempts = 10
            attempts_left = 10
            guess_label.config(text=fa("حدس: 10"))
            create_digit_boxes(5)


level_combobox = Combobox(
    window,
    style="Vibrant.TCombobox",
    values=("Easy", "Medium", "Hard"),
    state="readonly",
    justify="center"
)
level_combobox.set("Easy")
level_combobox.grid(row=3, column=1, pady=(0, 8), padx=10, sticky="ew")
level_combobox.bind("<<ComboboxSelected>>", level_combobox_selected)

hearts_frame = Frame(
    window,
    bg=BG_CARD,
    highlightbackground=BORDER_COLOR,
    highlightthickness=1,
    padx=10,
    pady=6
)
hearts_frame.grid(row=4, column=0, columnspan=3, pady=(0, 10), padx=12)

hearts_label = Label(
    hearts_frame,
    text=fa("قلب‌ها: 3"),
    bg=BG_CARD,
    fg=TEXT_MAIN,
    font=("Tahoma", 10, "bold")
)
hearts_label.pack(side="left", padx=6)

heart_button = Button(
    hearts_frame,
    text=fa("استفاده از 1 قلب"),
    bg=BTN_HEART,
    fg="white",
    activebackground=BTN_HEART_HOVER,
    activeforeground="white",
    relief="flat",
    bd=0,
    cursor="hand2",
    font=("Tahoma", 9, "bold"),
    padx=8,
    pady=3,
    state="disabled",
    command=use_heart_button_clicked
)
heart_button.pack(side="left", padx=6)

hint_label = Label(
    hearts_frame,
    text=fa("راهنمای رقم: هنوز استفاده نشده"),
    bg=BG_CARD,
    fg=TEXT_MUTED,
    font=("Tahoma", 9)
)
hint_label.pack(side="left", padx=6)

entries_frame = Frame(window, bg=BG_MAIN)
entries_frame.grid(row=5, column=0, columnspan=3, pady=(0, 10), padx=10)

create_digit_boxes(3)

guess_button = Button(
    window,
    text="Guess",
    bg=BTN_GUESS,
    fg="white",
    activebackground=BTN_GUESS_HOVER,
    activeforeground="white",
    relief="flat",
    bd=0,
    cursor="hand2",
    font=("Tahoma", 10, "bold"),
    pady=6,
    command=guess_button_clicked
)

history_frame = Frame(window, bg=BG_MAIN)
history_frame.grid(row=7, column=0, columnspan=3, pady=(5, 10), padx=12, sticky="ew")

draw_stickman(60)
refresh_hearts_ui()
refresh_level_combobox_state()
window.after(100, ask_player_name_modal)

window.mainloop()