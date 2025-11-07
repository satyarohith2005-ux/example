import tkinter as tk
from tkinter import messagebox, ttk
import json
import os
from datetime import datetime, date
import threading
import time
import requests
from duckduckgo_search import DDGS  # For web search
from transformers import pipeline  # For AI summarization

# Constants
DATA_FILE = "user_data.json"
SEARCH_TIMEOUT = 80  # Seconds
SENSITIVE_KEYWORDS = ["adult", "sex", "porn", "violence", "drugs"]  # For 18+ restrictions

# Load user data
def load_user_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}

# Save user data
def save_user_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)

# Calculate age from DOB
def calculate_age(dob_str):
    try:
        dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
        today = date.today()
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        return age
    except ValueError:
        return None

# Check if query is sensitive
def is_sensitive_query(query):
    return any(keyword in query.lower() for keyword in SENSITIVE_KEYWORDS)

# Web search function (using DuckDuckGo)
def search_web(query):
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=5))
        return " ".join([r['body'] for r in results if 'body' in r])
    except Exception as e:
        return f"Search failed: {str(e)}"

# AI summarization (using Hugging Face)
def summarize_text(text, max_length=200):
    try:
        summarizer = pipeline("summarization", model="sshleifer/distilbart-cnn-12-6")  # Free model
        summary = summarizer(text, max_length=max_length, min_length=50, do_sample=False)
        return summary[0]['summary_text']
    except Exception as e:
        return f"Summarization failed: {str(e)}. Raw text: {text[:500]}"

# Main app class
class StudentInfoAI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("StudentInfoAI - Free Educational Tool")
        self.geometry("800x600")
        self.configure(bg="#f0f8ff")  # Light blue background
        self.user_data = load_user_data()
        self.current_user = None
        self.show_onboarding()

    def show_onboarding(self):
        # Clear window
        for widget in self.winfo_children():
            widget.destroy()

        # Title
        title = tk.Label(self, text="Welcome to StudentInfoAI!", font=("Arial", 24, "bold"), bg="#f0f8ff", fg="#2e8b57")
        title.pack(pady=20)

        # Privacy notice
        privacy = tk.Label(self, text="Privacy: All data is stored locally. No tracking or sharing. You can delete your data anytime.", 
                           font=("Arial", 10), bg="#f0f8ff", fg="#696969", wraplength=700)
        privacy.pack(pady=10)

        # Form frame
        form_frame = tk.Frame(self, bg="#f0f8ff")
        form_frame.pack(pady=20)

        tk.Label(form_frame, text="Name:", font=("Arial", 12), bg="#f0f8ff").grid(row=0, column=0, sticky="w", padx=10)
        self.name_entry = tk.Entry(form_frame, font=("Arial", 12))
        self.name_entry.grid(row=0, column=1, padx=10)

        tk.Label(form_frame, text="Date of Birth (YYYY-MM-DD):", font=("Arial", 12), bg="#f0f8ff").grid(row=1, column=0, sticky="w", padx=10)
        self.dob_entry = tk.Entry(form_frame, font=("Arial", 12))
        self.dob_entry.grid(row=1, column=1, padx=10)

        tk.Label(form_frame, text="Gender:", font=("Arial", 12), bg="#f0f8ff").grid(row=2, column=0, sticky="w", padx=10)
        self.gender_var = tk.StringVar()
        gender_combo = ttk.Combobox(form_frame, textvariable=self.gender_var, values=["Male", "Female", "Other"], font=("Arial", 12))
        gender_combo.grid(row=2, column=1, padx=10)

        tk.Label(form_frame, text="Are you a student?", font=("Arial", 12), bg="#f0f8ff").grid(row=3, column=0, sticky="w", padx=10)
        self.student_var = tk.BooleanVar()
        tk.Checkbutton(form_frame, variable=self.student_var, bg="#f0f8ff").grid(row=3, column=1, padx=10)

        # Submit button
        submit_btn = tk.Button(self, text="Start Using AI", font=("Arial", 14, "bold"), bg="#32cd32", fg="white", command=self.submit_onboarding)
        submit_btn.pack(pady=20)

    def submit_onboarding(self):
        name = self.name_entry.get().strip()
        dob = self.dob_entry.get().strip()
        gender = self.gender_var.get()
        is_student = self.student_var.get()

        if not name or not dob or not gender:
            messagebox.showerror("Error", "Please fill all fields.")
            return

        age = calculate_age(dob)
        if age is None:
            messagebox.showerror("Error", "Invalid DOB format (use YYYY-MM-DD).")
            return

        if age < 18:
            messagebox.showwarning("Age Restriction", "You must be 18+ to use this tool.")
            return

        if not is_student:
            messagebox.showwarning("Student Only", "This tool is free for students only.")
            return

        self.current_user = name
        self.user_data[name] = {"dob": dob, "age": age, "gender": gender, "is_student": is_student}
        save_user_data(self.user_data)
        self.show_main_interface()

    def show_main_interface(self):
        # Clear window
        for widget in self.winfo_children():
            widget.destroy()

        # Header
        header = tk.Label(self, text=f"Hello, {self.current_user}! Ask me anything (educational info only).", 
                          font=("Arial", 18, "bold"), bg="#f0f8ff", fg="#2e8b57")
        header.pack(pady=10)

        # Query frame
        query_frame = tk.Frame(self, bg="#f0f8ff")
        query_frame.pack(pady=10)

        tk.Label(query_frame, text="Your Question:", font=("Arial", 12), bg="#f0f8ff").grid(row=0, column=0, sticky="w")
        self.query_entry = tk.Entry(query_frame, width=50, font=("Arial", 12))
        self.query_entry.grid(row=0, column=1, padx=10)

        ask_btn = tk.Button(query_frame, text="Ask AI", font=("Arial", 12, "bold"), bg="#32cd32", fg="white", command=self.ask_ai)
        ask_btn.grid(row=0, column=2, padx=10)

        # Response area
        self.response_text = tk.Text(self, height=20, width=80, font=("Arial", 10), bg="#ffffff", fg="#000000")
        self.response_text.pack(pady=10)

        # Footer buttons
        footer_frame = tk.Frame(self, bg="#f0f8ff")
        footer_frame.pack(pady=10)

        delete_btn = tk.Button(footer_frame, text="Delete My Data", font=("Arial", 10), bg="#ff6347", fg="white", command=self.delete_data)
        delete_btn.grid(row=0, column=0, padx=10)

        exit_btn = tk.Button(footer_frame, text="Exit", font=("Arial", 10), bg="#696969", fg="white", command=self.quit)
        exit_btn.grid(row=0, column=1, padx=10)

    def ask_ai(self):
        query = self.query_entry.get().strip()
        if not query:
            messagebox.showerror("Error", "Please enter a question.")
            return

        age = self.user_data[self.current_user]["age"]
        if age < 18 and is_sensitive_query(query):
            self.response_text.delete(1.0, tk.END)
            self.response_text.insert(tk.END, "Sorry, this query contains restricted content for users under 18.")
            return

        self.response_text.delete(1.0, tk.END)
        self.response_text.insert(tk.END, "Searching the web and summarizing... (Max 80 seconds)")

        # Run search in a thread to avoid freezing GUI
        def search_thread():
            start_time = time.time()
            raw_data = search_web(query)
            if time.time() - start_time > SEARCH_TIMEOUT:
                summary = "Timeout: Could not complete in 80 seconds. Partial info: " + raw_data[:500]
            else:
                summary = summarize_text(raw_data)
            self.response_text.delete(1.0, tk.END)
            self.response_text.insert(tk.END, f"Summary: {summary}\n\nTime taken: {time.time() - start_time:.2f} seconds")

        threading.Thread(target=search_thread).start()

    def delete_data(self):
        if messagebox.askyesno("Confirm", "Delete all your data?"):
            if self.current_user in self.user_data:
                del self.user_data[self.current_user]
                save_user_data(self.user_data)
            messagebox.showinfo("Done", "Data deleted. Restart the app.")
            self.quit()

# Run the app
if __name__ == "__main__":
    app = StudentInfoAI()
    app.mainloop()

