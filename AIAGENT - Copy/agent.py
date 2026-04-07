import requests
from config import OPENROUTER_API_KEY

URL = "https://openrouter.ai/api/v1/chat/completions"

headers = {
    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    "Content-Type": "application/json",
}

# store conversation
messages = [
    {"role": "system", "content": "You are a helpful AI chatbot. Answer simply."}
]


def chat(user_input):
    messages.append({"role": "user", "content": user_input})

    data = {
        "model": "openai/gpt-3.5-turbo",
        "messages": messages
    }

    response = requests.post(URL, headers=headers, json=data)
    result = response.json()

    reply = result["choices"][0]["message"]["content"]

    messages.append({"role": "assistant", "content": reply})

    return reply


if __name__ == "__main__":
    print("=== AI Chatbot ===")
    print("Type 'exit' to quit")

    while True:
        user = input("\nYou: ")

        if user.lower() == "exit":
            break

        answer = chat(user)
        print("\nBot:", answer)