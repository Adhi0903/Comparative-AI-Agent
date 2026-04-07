from flask import Flask, render_template_string, request, jsonify
import requests
import sqlite3
import datetime
from ddgs import DDGS
from config import OPENROUTER_API_KEY

app = Flask(__name__)

URL = "https://openrouter.ai/api/v1/chat/completions"

headers = {
    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    "Content-Type": "application/json",
}

# ================= DATABASE =================

conn = sqlite3.connect("chat.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT,
    content TEXT,
    timestamp TEXT
)
""")
conn.commit()


def save_message(role, content):
    time = datetime.datetime.now().strftime("%H:%M")
    cursor.execute(
        "INSERT INTO messages (role, content, timestamp) VALUES (?, ?, ?)",
        (role, content, time),
    )
    conn.commit()


def load_messages():
    cursor.execute("SELECT role, content, timestamp FROM messages")
    return cursor.fetchall()


def clear_messages():
    cursor.execute("DELETE FROM messages")
    conn.commit()


# ================= WEB SEARCH =================

def web_search(query):
    results = []
    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=3):
            results.append(r.get("body", ""))
    return "\n".join(results)


# ================= HTML =================

HTML = """
<!DOCTYPE html>
<html>
<head>
<title>AI Assistant</title>
<style>
body{margin:0;height:100vh;display:flex;font-family:Arial;background:linear-gradient(135deg,#0f2027,#203a43,#2c5364);color:white}
#sidebar{width:260px;background:black;padding:10px;overflow:auto}
#main{flex:1;display:flex;flex-direction:column}
#chat{flex:1;padding:15px;overflow:auto}
.user{color:#00ffcc;text-align:right;margin:6px}
.bot{color:white;text-align:left;margin:6px}
.time{font-size:10px;color:gray}
footer{display:flex;padding:10px;background:black}
input{flex:1;padding:10px;border:none;border-radius:10px}
button{margin-left:5px;border:none;border-radius:10px;padding:10px;cursor:pointer}
.listening{animation:pulse 1s infinite;background:red!important}
@keyframes pulse{0%{box-shadow:0 0 0 0 red;}70%{box-shadow:0 0 0 10px transparent;}100%{box-shadow:0 0 0 0 transparent;}}
</style>
</head>

<body>

<div id="sidebar">
<h3>🧠 Memory</h3>
<div id="history"></div>
</div>

<div id="main">

<div id="chat"></div>

<footer>
<input id="msg" placeholder="Type message...">
<button onclick="send()">Send</button>
<button id="micBtn" onclick="startVoice(this)">🎤</button>
<input type="file" id="fileInput" onchange="uploadFile()">
<button onclick="clearChat()">Clear</button>
</footer>

</div>

<script>

let recognizing=false;
let recognition;

function add(role,text,time){
chat.innerHTML+=`
<div class='${role}'>
${text}
<div class='time'>${time}</div>
</div>`;
chat.scrollTop=chat.scrollHeight;
}

function refreshMemory(){
fetch("/history").then(r=>r.json()).then(d=>{
history.innerHTML="";
d.forEach(m=>{
history.innerHTML+=`${m.role}: ${m.content}<hr>`;
});
});
}

function send(){
let t=msg.value;
if(!t)return;

let now=new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'});
add("user",t,now);

chat.innerHTML+="<div id='typing'>Bot is typing...</div>";

fetch("/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:t})})
.then(r=>r.json())
.then(d=>{
document.getElementById("typing").remove();
add("bot",d.reply,d.time);
msg.value="";
refreshMemory();
});
}

function startVoice(btn){
if(!recognizing){
recognition=new(window.SpeechRecognition||window.webkitSpeechRecognition)();
recognition.continuous=true;
recognition.start();
recognizing=true;
btn.classList.add("listening");
recognition.onresult=e=>msg.value=e.results[0][0].transcript;
}else{
recognition.stop();
recognizing=false;
btn.classList.remove("listening");
}
}

function clearChat(){
fetch("/clear",{method:"POST"}).then(()=>{
chat.innerHTML="";
history.innerHTML="";
});
}

function uploadFile(){
let f=fileInput.files[0];
if(!f)return;

add("user","📄 Uploaded: "+f.name,new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'}));
chat.innerHTML+="<div class='bot'>Analyzing file...</div>";

let fd=new FormData();
fd.append("file",f);

fetch("/upload",{method:"POST",body:fd})
.then(r=>r.json())
.then(d=>{
add("bot",d.reply,d.time);
refreshMemory();
});
}

refreshMemory();

</script>

</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/chat", methods=["POST"])
def chat():
    user = request.json["message"]
    save_message("user", user)

    search = web_search(user)

    r = requests.post(URL, headers=headers, json={
        "model": "openai/gpt-3.5-turbo",
        "messages": [
            {"role":"system","content":"You are a concise AI assistant."},
            {"role":"user","content":user},
            {"role":"system","content":search}
        ]
    })

    data=r.json()
    reply=data["choices"][0]["message"]["content"]

    save_message("bot", reply)

    return jsonify({"reply":reply,"time":datetime.datetime.now().strftime("%H:%M")})


@app.route("/upload", methods=["POST"])
def upload():
    file=request.files["file"]
    content=file.read().decode("utf-8",errors="ignore")[:6000]

    r=requests.post(URL,headers=headers,json={
        "model":"openai/gpt-3.5-turbo",
        "messages":[
            {"role":"system","content":"Analyze document"},
            {"role":"user","content":content}
        ]
    })

    data=r.json()
    if "choices" not in data:
        return jsonify({"reply":"⚠️ File too large or API error","time":datetime.datetime.now().strftime("%H:%M")})

    reply=data["choices"][0]["message"]["content"]
    save_message("bot",reply)

    return jsonify({"reply":reply,"time":datetime.datetime.now().strftime("%H:%M")})


@app.route("/history")
def history():
    rows=load_messages()
    return jsonify([{"role":r[0],"content":r[1],"timestamp":r[2]} for r in rows])


@app.route("/clear", methods=["POST"])
def clear():
    clear_messages()
    return "",204


if __name__=="__main__":
    app.run(debug=True)