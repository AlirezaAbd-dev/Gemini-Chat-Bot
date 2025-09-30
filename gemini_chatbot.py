import os
import json
import datetime
import threading
from google import genai
import tiktoken
import customtkinter as ctk
from tkinter import scrolledtext, filedialog

from dotenv import load_dotenv
import os

load_dotenv()  # به طور پیش‌فرض از فایل .env در پوشهٔ جاری می‌خواند
API_KEY = os.environ.get("GEMINI_API_KEY")

# ظاهر CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# تنظیم کلید API
os.environ["GEMINI_API_KEY"] = API_KEY
client = genai.Client()

MAX_TOKENS = 32000
SESSIONS_FILE = "sessions.json"


class GeminiChatApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("چت‌بات Gemini 2.5 Pro")
        self.geometry("1200x700")

        # بارگذاری سشن‌ها
        self.sessions = self.load_sessions()
        self.current_session = None

        # ساخت رابط کاربری
        self.create_widgets()

        # اگر سشنی هست → اولی رو باز کن، وگرنه یکی بساز
        if self.sessions:
            first_session = list(self.sessions.keys())[0]
            self.load_chat(first_session)
        else:
            self.new_session()

    # ---------------------- مدیریت فایل sessions ----------------------
    def load_sessions(self):
        if os.path.exists(SESSIONS_FILE):
            with open(SESSIONS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def save_sessions(self):
        with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.sessions, f, ensure_ascii=False, indent=2)

    def count_tokens(self, text):
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))

    # ---------------------- رابط کاربری ----------------------
    def create_widgets(self):
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # سایدبار
        sidebar = ctk.CTkFrame(main_frame, width=250)
        sidebar.pack(side="right", fill="y", padx=(10, 0))

        sidebar_title = ctk.CTkLabel(
            sidebar, text="📂 لیست چت‌ها", font=("Tahoma", 16, "bold")
        )
        sidebar_title.pack(pady=10)

        new_session_btn = ctk.CTkButton(
            sidebar, text="➕ شروع چت جدید", command=self.new_session
        )
        new_session_btn.pack(pady=5, padx=10, fill="x")

        self.chat_buttons_frame = ctk.CTkFrame(sidebar)
        self.chat_buttons_frame.pack(fill="y", expand=True, padx=5, pady=5)

        clear_btn = ctk.CTkButton(
            sidebar,
            text="🗑️ پاک کردن سشن",
            command=self.clear_current_session,
            fg_color="red",
        )
        clear_btn.pack(pady=5, padx=10, fill="x")

        token_frame = ctk.CTkFrame(sidebar)
        token_frame.pack(pady=20, padx=10, fill="x")

        ctk.CTkLabel(
            token_frame, text="📊 اطلاعات توکن", font=("Tahoma", 14, "bold")
        ).pack(pady=5)

        self.input_tokens_label = ctk.CTkLabel(token_frame, text="ورودی: 0")
        self.input_tokens_label.pack(pady=2)

        self.output_tokens_label = ctk.CTkLabel(token_frame, text="خروجی: 0")
        self.output_tokens_label.pack(pady=2)

        self.remaining_tokens_label = ctk.CTkLabel(
            token_frame, text=f"باقیمانده: {MAX_TOKENS}"
        )
        self.remaining_tokens_label.pack(pady=2)

        # بخش اصلی چت
        chat_frame = ctk.CTkFrame(main_frame)
        chat_frame.pack(side="right", fill="both", expand=True)

        title_label = ctk.CTkLabel(
            chat_frame, text="💬 ChatBot شخصی", font=("Tahoma", 20, "bold")
        )
        title_label.pack(pady=10)

        self.chat_display = scrolledtext.ScrolledText(
            chat_frame,
            wrap="word",
            font=("Tahoma", 12),
            bg="#2b2b2b",
            fg="white",
            insertbackground="white",
        )
        self.chat_display.pack(fill="both", expand=True, padx=10, pady=10)
        self.chat_display.tag_configure("rtl", justify="right")
        self.chat_display.config(state="disabled")

        # ورودی پیام
        input_frame = ctk.CTkFrame(chat_frame)
        input_frame.pack(fill="x", padx=10, pady=10)

        self.simplify_var = ctk.BooleanVar()
        simplify_checkbox = ctk.CTkCheckBox(
            input_frame, text="📘 پاسخ ساده", variable=self.simplify_var
        )
        simplify_checkbox.pack(side="right", padx=5)

        self.user_input = ctk.CTkTextbox(input_frame, height=80)
        self.user_input.pack(side="left", fill="x", expand=True, padx=5)
        self.user_input.bind(
            "<Return>", lambda e: self.send_message() if not e.state & 0x1 else None
        )

        send_btn = ctk.CTkButton(
            input_frame, text="🚀 ارسال", command=self.send_message, width=100
        )
        send_btn.pack(side="right", padx=5)

        file_btn = ctk.CTkButton(
            input_frame,
            text="📎 ارسال فایل",
            command=self.upload_file,
            width=100,
            fg_color="#FF9800",
        )
        file_btn.pack(side="right", padx=5)

    # ---------------------- مدیریت سشن ----------------------
    def new_session(self):
        session_id = f"چت {len(self.sessions) + 1} - {datetime.datetime.now().strftime('%H:%M:%S')}"
        self.sessions[session_id] = {"history": [], "files": []}
        self.save_sessions()
        self.current_session = session_id
        self.update_chat_buttons()
        self.update_chat_display()

    def load_chat(self, session_id):
        self.current_session = session_id

        # اگر history یا files نبود → درست کن
        if "history" not in self.sessions[self.current_session]:
            self.sessions[self.current_session]["history"] = []
        if "files" not in self.sessions[self.current_session]:
            self.sessions[self.current_session]["files"] = []

        self.save_sessions()
        self.update_chat_buttons()
        self.update_chat_display()
        self.update_token_info()

    def clear_current_session(self):
        if self.current_session:
            self.sessions[self.current_session] = {"history": [], "files": []}
            self.save_sessions()
            self.update_chat_display()
            self.update_token_info()

    def update_chat_buttons(self):
        for widget in self.chat_buttons_frame.winfo_children():
            widget.destroy()

        for session_id in self.sessions.keys():
            btn = ctk.CTkButton(
                self.chat_buttons_frame,
                text="\u202b" + session_id,  # راست‌چین
                command=lambda s=session_id: self.load_chat(s),
                fg_color="#2196F3" if session_id == self.current_session else "#607D8B",
                hover_color="#546E7A",
                font=("Tahoma", 13, "bold"),
            )
            btn.pack(fill="x", pady=5)

    # ---------------------- نمایش چت ----------------------
    def update_chat_display(self):
        self.chat_display.config(state="normal")
        self.chat_display.delete(1.0, "end")

        if not self.current_session:
            self.chat_display.config(state="disabled")
            return

        session = self.sessions[self.current_session]
        history = session["history"]

        for h in history:
            self.chat_display.insert("end", "کاربر: ", ("user_tag", "rtl"))
            self.chat_display.insert("end", f"{h['user']}\n\n", ("user_text", "rtl"))

            self.chat_display.insert("end", "پاسخ: ", ("bot_tag", "rtl"))
            self.chat_display.insert("end", f"{h['bot']}\n\n", ("bot_text", "rtl"))

            self.chat_display.insert(
                "end", "🔗 سوالات مرتبط:\n", ("related_tag", "rtl")
            )
            self.chat_display.insert(
                "end", f"{h['related']}\n\n", ("related_text", "rtl")
            )
            self.chat_display.insert("end", "-" * 80 + "\n\n", ("separator", "rtl"))

        self.chat_display.tag_config(
            "user_tag",
            foreground="#4da6ff",
            font=("Tahoma", 11, "bold"),
            justify="right",
        )
        self.chat_display.tag_config("user_text", foreground="white", justify="right")
        self.chat_display.tag_config(
            "bot_tag",
            foreground="#a3f7bf",
            font=("Tahoma", 11, "bold"),
            justify="right",
        )
        self.chat_display.tag_config("bot_text", foreground="white", justify="right")
        self.chat_display.tag_config(
            "related_tag",
            foreground="#ffcc00",
            font=("Tahoma", 10, "bold"),
            justify="right",
        )
        self.chat_display.tag_config(
            "related_text", foreground="#cccccc", justify="right"
        )
        self.chat_display.tag_config("separator", foreground="#555555", justify="right")

        self.chat_display.see("end")
        self.chat_display.config(state="disabled")

    # ---------------------- مدیریت پیام ----------------------
    def send_message(self):
        user_text = self.user_input.get("1.0", "end-1c").strip()
        if not user_text or not self.current_session:
            return

        self.user_input.delete("1.0", "end")

        self.chat_display.config(state="normal")
        self.chat_display.insert("end", "⏳ در حال پردازش...\n", ("processing", "rtl"))
        self.chat_display.tag_config("processing", foreground="yellow", justify="right")
        self.chat_display.see("end")
        self.chat_display.config(state="disabled")

        thread = threading.Thread(target=self.process_message, args=(user_text,))
        thread.start()

    def process_message(self, user_text):
        session = self.sessions[self.current_session]
        history = session["history"]
        attached_files = session.get("files", [])

        conversation_text = "".join(
            [f"User: {h['user']}\nBot: {h['bot']}\n" for h in history]
        )

        if attached_files:
            files_text = "\n".join(
                [f"[فایل: {os.path.basename(f)}]" for f in attached_files]
            )
            prompt = f"{conversation_text}\nفایل‌ها: {files_text}\nUser: {user_text}\n"
        else:
            prompt = conversation_text + f"User: {user_text}\n"

        if self.simplify_var.get():
            prompt += " لطفاً پاسخ را به زبان ساده بده.\n"

        input_tokens = self.count_tokens(prompt)

        try:
            response = client.models.generate_content(
                model="gemini-2.5-pro", contents=prompt
            )
            main_answer = response.text
            output_tokens = self.count_tokens(main_answer)
            remaining_tokens = MAX_TOKENS - (input_tokens + output_tokens)

            questions_prompt = (
                f"{prompt} لطفاً ۳ تا ۵ سوال مهم مرتبط با این پرسش‌ها بساز."
            )
            questions_response = client.models.generate_content(
                model="gemini-2.5-pro", contents=questions_prompt
            )
            related_questions = questions_response.text

            history.append(
                {
                    "user": user_text,
                    "bot": main_answer,
                    "related": related_questions,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                }
            )

            self.sessions[self.current_session]["history"] = history
            self.save_sessions()

            self.after(0, self.update_after_response)

        except Exception as e:
            self.after(0, self.show_error, str(e))

    def update_after_response(self):
        self.update_chat_display()
        self.update_token_info()

    def update_token_info(self):
        if not self.current_session:
            return
        history = self.sessions[self.current_session]["history"]
        total_in = sum(h.get("input_tokens", 0) for h in history)
        total_out = sum(h.get("output_tokens", 0) for h in history)
        remaining = MAX_TOKENS - (total_in + total_out)
        self.input_tokens_label.configure(text=f"ورودی: {total_in}")
        self.output_tokens_label.configure(text=f"خروجی: {total_out}")
        self.remaining_tokens_label.configure(text=f"باقیمانده: {remaining}")

    def show_error(self, error_message):
        self.chat_display.config(state="normal")
        self.chat_display.insert(
            "end", f"\n❌ خطا: {error_message}\n\n", ("error", "rtl")
        )
        self.chat_display.tag_config("error", foreground="red", justify="right")
        self.chat_display.see("end")
        self.chat_display.config(state="disabled")

    # ---------------------- مدیریت فایل ----------------------
    def upload_file(self):
        file_path = filedialog.askopenfilename()
        if file_path and self.current_session:
            self.sessions[self.current_session]["files"].append(file_path)
            self.save_sessions()
            self.chat_display.config(state="normal")
            self.chat_display.insert(
                "end",
                f"📎 فایل ضمیمه شد: {os.path.basename(file_path)}\n",
                ("file", "rtl"),
            )
            self.chat_display.tag_config("file", foreground="#00ffff", justify="right")
            self.chat_display.config(state="disabled")


if __name__ == "__main__":
    app = GeminiChatApp()
    app.mainloop()
