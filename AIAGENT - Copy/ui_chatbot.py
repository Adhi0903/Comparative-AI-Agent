import tkinter as tk
from tkinter import scrolledtext
import requests
from config import OPENROUTER_API_KEY

URL = "https://openrouter.ai/api/v1/chat/completions"

headers = {
    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    "Content-Type": "application/json",
}

# conversation memory
messages = [
    {"role": "system", "content": "You are a helpful AI chatbot. Answer simply."}
]


def send_message():
    user_text = entry.get()
    if not user_text:
        return

    chat_box.insert(tk.END, "You: " + user_text + "\n")
    entry.delete(0, tk.END)

    messages.append({"role": "user", "content": user_text})

    data = {
        "model": "openai/gpt-3.5-turbo",
        "messages": messages
    }

    response = requests.post(URL, headers=headers, json=data)
    result = response.json()

    reply = result["choices"][0]["message"]["content"]

    messages.append({"role": "assistant", "content": reply})

    chat_box.insert(tk.END, "Bot: " + reply + "\n\n")
    chat_box.see(tk.END)


# UI setup
root = tk.Tk()
root.title("AI Chatbot")
root.geometry("500x600")

chat_box = scrolledtext.ScrolledText(root, wrap=tk.WORD)
chat_box.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

entry = tk.Entry(root)
entry.pack(padx=10, pady=5, fill=tk.X)

send_btn = tk.Button(root, text="Send", command=send_message)
send_btn.pack(pady=5)

root.mainloop()