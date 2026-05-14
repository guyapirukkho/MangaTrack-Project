import socket
import socketserver
import threading
import time
import json
import os
import requests
from dotenv import load_dotenv
import protocol
import datetime 
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# โหลด Config DISCORD BOT
load_dotenv("MANGA1.env") 

try:
    config_str = os.getenv("DISCORD_CONFIGS", "[]")
    WEBHOOK_CONFIGS = json.loads(config_str)
except Exception as e:
    WEBHOOK_CONFIGS = []

# สถานะของ Server
CLIENTS = {}
CLIENT_EMAILS = {}
DB_FILE = "database.json"

#เพิ่ม Mutex Lock ป้องกันไฟล์พังจากการเขียนข้อมูลพร้อมกันหลาย Thread
db_lock = threading.Lock()

def save_db(data):
    with db_lock:
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

def load_db():
    with db_lock:
        if not os.path.exists(DB_FILE):
            return {"manga_list": {}}
        with open(DB_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)

# ----------------- 1. UDP DISCOVERY -----------------
def udp_listener():
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    udp_socket.bind(('', 5000))
    print("[UDP] เปิดรอรับการค้นหาที่ Port 5000...")

    while True:
        data, addr = udp_socket.recvfrom(1024)
        if data == b"MAP_DISCOVER":
            udp_socket.sendto(b"MAP_SERVER_ACK", addr)

# ----------------- 2. TCP CONNECTION POOL -----------------
USERS_FILE = "users.json"
LOGIN_LOGS_FILE = "login_logs.json"

def save_users(data):
    with db_lock:
        with open(USERS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

def load_users():
    with db_lock:
        if not os.path.exists(USERS_FILE):
            return {}
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)

def log_user_action(email, action):
    with db_lock:
        logs = []
        if os.path.exists(LOGIN_LOGS_FILE):
            with open(LOGIN_LOGS_FILE, 'r', encoding='utf-8') as f:
                logs = json.load(f)
        
        logs.append({
            "email": email,
            "action": action,
            "time": datetime.datetime.now().isoformat()
        })
        
        with open(LOGIN_LOGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(logs, f, indent=2, ensure_ascii=False)

def get_email_credentials():
    sender_email = None
    app_password = None
    try:
        if os.path.exists("EMAILUSER.env"):
            with open("EMAILUSER.env", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("USER"):
                        sender_email = line.split("=")[1].strip()
                    elif line.startswith("PASSWORD"):
                        app_password = line.split("=")[1].strip()
    except Exception as e:
        print(f"[Email Config Error] {e}")
    return sender_email, app_password

def send_welcome_email(email):
    sender_email, app_password = get_email_credentials()
    if not sender_email or not app_password:
        return
    
    msg = MIMEMultipart('alternative')
    msg['From'] = sender_email
    msg['To'] = email
    msg['Subject'] = "ยินดีตอนรับสู่เว็บไซต์ manga track"

    html_body = f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #333;">
        <h2 style="color: #2c3e50;">ยินดีตอนรับสู่เว็บไซต์ manga track</h2>
        <p>คุณได้ทำการสมัครสมาชิกและเข้าสู่ระบบสำเร็จแล้ว</p>
      </body>
    </html>
    """
    msg.attach(MIMEText(html_body, 'html', 'utf-8'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, app_password)
        server.sendmail(sender_email, email, msg.as_string())
        server.quit()
        print(f"[Email] ส่งอีเมลต้อนรับไปยัง {email} สำเร็จ!")
    except Exception as e:
        print(f"[Email Error] เกิดข้อผิดพลาดในการส่งอีเมลต้อนรับ: {e}")

def send_login_email(email):
    sender_email, app_password = get_email_credentials()
    if not sender_email or not app_password:
        return
    
    msg = MIMEMultipart('alternative')
    msg['From'] = sender_email
    msg['To'] = email
    msg['Subject'] = "แจ้งเตือนการเข้าสู่ระบบ MangaTrack"

    html_body = f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #333;">
        <h2 style="color: #2c3e50;">แจ้งเตือนความปลอดภัย</h2>
        <p>บัญชีของคุณเพิ่งมีการเข้าสู่ระบบเข้าใช้งานเว็บไซต์ MangaTrack</p>
        <p>เวลาเข้าสู่ระบบ: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p style="color: #7f8c8d; font-size: 12px; margin-top: 20px;">หากคุณไม่ได้เป็นผู้เข้าสู่ระบบ โปรดเปลี่ยนรหัสผ่านทันที</p>
      </body>
    </html>
    """
    msg.attach(MIMEText(html_body, 'html', 'utf-8'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, app_password)
        server.sendmail(sender_email, email, msg.as_string())
        server.quit()
        print(f"[Email] ส่งอีเมลแจ้งเตือนล็อกอินไปยัง {email} สำเร็จ!")
    except Exception as e:
        print(f"[Email Error] เกิดข้อผิดพลาดในการส่งอีเมลแจ้งเตือนล็อกอิน: {e}")

def send_terminal_connect_email(email):
    sender_email, app_password = get_email_credentials()
    if not sender_email or not app_password:
        return
    
    msg = MIMEMultipart('alternative')
    msg['From'] = sender_email
    msg['To'] = email
    msg['Subject'] = "MangaTrack Terminal - เชื่อมต่อสำเร็จ"

    html_body = f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #333;">
        <h2 style="color: #2c3e50;">เชื่อมต่อ Server สำเร็จ</h2>
        <p>อีเมลนี้ถูกใช้เพื่อเชื่อมต่อเข้าสู่ MangaTrack ผ่าน Terminal</p>
        <p>เวลาเชื่อมต่อ: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
      </body>
    </html>
    """
    msg.attach(MIMEText(html_body, 'html', 'utf-8'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, app_password)
        server.sendmail(sender_email, email, msg.as_string())
        server.quit()
        print(f"[Email] ส่งอีเมลแจ้งเชื่อมต่อ Terminal ไปยัง {email} สำเร็จ!")
    except Exception as e:
        print(f"[Email Error] เกิดข้อผิดพลาดในการส่งอีเมลเชื่อมต่อ Terminal: {e}")

def send_terminal_track_email(email, manga_name):
    sender_email, app_password = get_email_credentials()
    if not sender_email or not app_password:
        return
    
    msg = MIMEMultipart('alternative')
    msg['From'] = sender_email
    msg['To'] = email
    msg['Subject'] = f"MangaTrack - เริ่มติดตาม {manga_name}"

    html_body = f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #333;">
        <h2 style="color: #2c3e50;">เริ่มติดตามมังงะใหม่</h2>
        <p>คุณได้ทำการเพิ่มมังงะเรื่อง <strong>{manga_name}</strong> เข้าสู่ระบบติดตามผ่าน Terminal เรียบร้อยแล้ว</p>
        <p>ระบบจะแจ้งเตือนคุณเมื่อมีตอนใหม่</p>
      </body>
    </html>
    """
    msg.attach(MIMEText(html_body, 'html', 'utf-8'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, app_password)
        server.sendmail(sender_email, email, msg.as_string())
        server.quit()
        print(f"[Email] ส่งอีเมลแจ้งติดตามเรื่อง {manga_name} ไปยัง {email} สำเร็จ!")
    except Exception as e:
        print(f"[Email Error] เกิดข้อผิดพลาดในการส่งอีเมลติดตาม: {e}")

class MangaTCPHandler(socketserver.BaseRequestHandler):
    def handle(self):
        client_socket = self.request
        addr = self.client_address
        print(f"[TCP] ไคลเอนต์ {addr} เชื่อมต่อแล้ว")
        CLIENTS[addr] = client_socket
        client_socket.settimeout(65.0) 
        
        try:
            while True:
                header = client_socket.recv(5)
                if not header: break
                
                opcode, length = protocol.parse_header(header)
                
                payload = b''
                while len(payload) < length:
                    chunk = client_socket.recv(length - len(payload))
                    if not chunk: break
                    payload += chunk

                if opcode == protocol.OP_PING:
                    client_socket.sendall(protocol.create_packet(protocol.OP_PONG))
                
                elif opcode == protocol.OP_REQ_SUB:
                    data = json.loads(payload.decode('utf-8'))
                    manga_name = data.get('manga_name')
                    user_email = data.get('email')
                    print(f"[TCP] {addr} ขอติดตาม: {manga_name}")
                    
                    db = load_db()
                    if manga_name not in db["manga_list"]:
                        db["manga_list"][manga_name] = {
                            "latest_chapter": 0,
                            "last_checked": 0,
                            "subscribers": []
                        }
                    
                    if "subscribers" not in db["manga_list"][manga_name]:
                        db["manga_list"][manga_name]["subscribers"] = []
                    
                    if user_email and user_email not in db["manga_list"][manga_name]["subscribers"]:
                        db["manga_list"][manga_name]["subscribers"].append(user_email)
                        
                    save_db(db)
                    threading.Thread(target=process_manga_task, args=(manga_name,), daemon=True).start()
                    
                    if user_email:
                        threading.Thread(target=send_terminal_track_email, args=(user_email, manga_name), daemon=True).start()
                    
                    res = protocol.create_packet(protocol.OP_RES_OK, {"msg": f"ลงทะเบียนติดตาม {manga_name} ในระบบแล้ว!"})
                    client_socket.sendall(res)

                elif opcode == protocol.OP_REQ_TERM_CONNECT:
                    data = json.loads(payload.decode('utf-8'))
                    user_email = data.get('email')
                    if user_email:
                        CLIENT_EMAILS[addr] = user_email
                        print(f"[TCP] {addr} เชื่อมต่อด้วยอีเมล: {user_email}")
                        threading.Thread(target=send_terminal_connect_email, args=(user_email,), daemon=True).start()
                        res = protocol.create_packet(protocol.OP_RES_OK, {"msg": f"เชื่อมต่อสำเร็จ และส่งอีเมลแจ้งเตือนไปที่ {user_email} แล้ว"})
                        client_socket.sendall(res)

                elif opcode == protocol.OP_REQ_REGISTER:
                    data = json.loads(payload.decode('utf-8'))
                    username = data.get('username')
                    email = data.get('email')
                    password = data.get('password')
                    
                    users = load_users()
                    if any(u.get('email') == email for u in users.values()):
                        res = protocol.create_packet(protocol.OP_RES_ERR, {"detail": "Email already registered"})
                        client_socket.sendall(res)
                    else:
                        users[username] = {"username": username, "email": email, "password": password}
                        save_users(users)
                        
                        log_user_action(email, "login")
                        threading.Thread(target=send_welcome_email, args=(email,), daemon=True).start()
                        
                        res = protocol.create_packet(protocol.OP_RES_OK, {"detail": "Registered successfully", "token": f"token_{username}"})
                        client_socket.sendall(res)
                        
                elif opcode == protocol.OP_REQ_LOGIN:
                    data = json.loads(payload.decode('utf-8'))
                    email = data.get('email')
                    password = data.get('password')
                    
                    users = load_users()
                    user = next((u for u in users.values() if u.get('email') == email and u.get('password') == password), None)
                    if user:
                        log_user_action(email, "login")
                        threading.Thread(target=send_login_email, args=(email,), daemon=True).start()
                        res = protocol.create_packet(protocol.OP_RES_OK, {"detail": "Login successful", "token": f"token_{user['username']}"})
                        client_socket.sendall(res)
                    else:
                        res = protocol.create_packet(protocol.OP_RES_ERR, {"detail": "Invalid credentials"})
                        client_socket.sendall(res)
                
                elif opcode == protocol.OP_REQ_LOGOUT:
                    data = json.loads(payload.decode('utf-8'))
                    email = data.get('email')
                    log_user_action(email, "logout")
                    res = protocol.create_packet(protocol.OP_RES_OK, {"detail": "Logged out"})
                    client_socket.sendall(res)
                    
                elif opcode == protocol.OP_REQ_SYNC_UP:
                    data = json.loads(payload.decode('utf-8'))
                    email = data.get('email')
                    sync_data = data.get('sync_data', {})
                    
                    users = load_users()
                    user = next((u for u in users.values() if u.get('email') == email), None)
                    if user:
                        user['sync_data'] = sync_data
                        save_users(users)
                        res = protocol.create_packet(protocol.OP_RES_OK, {"detail": "Sync data saved"})
                        client_socket.sendall(res)
                    else:
                        res = protocol.create_packet(protocol.OP_RES_ERR, {"detail": "User not found"})
                        client_socket.sendall(res)

                elif opcode == protocol.OP_REQ_SYNC_DOWN:
                    data = json.loads(payload.decode('utf-8'))
                    email = data.get('email')
                    
                    users = load_users()
                    user = next((u for u in users.values() if u.get('email') == email), None)
                    if user:
                        sync_data = user.get('sync_data', {})
                        res = protocol.create_packet(protocol.OP_RES_OK, {"sync_data": sync_data})
                        client_socket.sendall(res)
                    else:
                        res = protocol.create_packet(protocol.OP_RES_ERR, {"detail": "User not found"})
                        client_socket.sendall(res)

        except socket.timeout:
            print(f"[TCP] {addr} หมดเวลาการเชื่อมต่อ (Timeout)")
        except Exception as e:
            print(f"[TCP] Error กับ {addr}: {e}")
        finally:
            if addr in CLIENTS:
                del CLIENTS[addr]
            if addr in CLIENT_EMAILS:
                del CLIENT_EMAILS[addr]

def tcp_server():
    socketserver.TCPServer.allow_reuse_address = True
    server = socketserver.ThreadingTCPServer(('0.0.0.0', 5001), MangaTCPHandler)
    print("[TCP] เปิดรับการเชื่อมต่อที่ Port 5001 ด้วย ThreadingTCPServer...")
    server.serve_forever()

# ----------------- 3. API POLLING & NOTIFICATION -----------------
def fetch_real_manga_data(manga_title):
    """ดึงข้อมูลจริงจาก MangaDex API พร้อมระบบป้องกันการค้าง (Timeout/User-Agent)"""
    
    # เพิ่ม User-Agent เพื่อบอกเว็บ MangaDex ว่าเราเป็นใคร จะได้ไม่โดนบล็อก
    headers = {"User-Agent": "MangaTrackerBot/1.0"}
    
    try:
        #ใส่ headers และ timeout=10 ในทุกๆ การดึงข้อมูล
        search_res = requests.get(f"https://api.mangadex.org/manga", params={"title": manga_title, "limit": 1}, headers=headers, timeout=10).json()
        if not search_res.get("data"): return None
        
        manga_data = search_res["data"][0]
        manga_id = manga_data["id"]
        
        title_dict = manga_data["attributes"]["title"]
        official_title = title_dict.get("en") or title_dict.get("ja-ro") or list(title_dict.values())[0]
        
        desc_dict = manga_data["attributes"].get("description", {})
        synopsis = desc_dict.get("th") or desc_dict.get("en") or "ไม่มีเรื่องย่ออธิบายไว้"
        if len(synopsis) > 250: synopsis = synopsis[:250] + "..."
            
        status = manga_data["attributes"].get("status", "Unknown").capitalize()
        
        tags = [tag["attributes"]["name"].get("en") for tag in manga_data["attributes"].get("tags", []) if tag["attributes"]["name"].get("en")]
        genres = ", ".join(tags[:4]) if tags else "ไม่ระบุแนวเรื่อง"

        feed_res = requests.get(
            f"https://api.mangadex.org/manga/{manga_id}/feed",
            params={"limit": 1, "order[chapter]": "desc", "translatedLanguage[]": ["en", "th"]},
            headers=headers, timeout=10
        ).json()
        
        if not feed_res.get("data"): return None
            
        latest_ch = feed_res["data"][0]
        chapter_num = latest_ch["attributes"]["chapter"]
        lang = latest_ch["attributes"]["translatedLanguage"]
        chapter_id = latest_ch["id"]
        
        chapter_title = latest_ch["attributes"].get("title") or "ไม่มีชื่อตอน"
        
        #ใช้ระบบสร้างภาพปกสำหรับ Discord ของ MangaDex โดยตรง (สวยกว่า และไม่โดนบล็อกชัวร์ๆ)
        cover_url = f"https://og.mangadex.org/og-image/manga/{manga_id}"
                
        return {
            "official_title": official_title,
            "chapter_title": chapter_title,
            "chapter": chapter_num,
            "language": lang.upper(),
            "read_url": f"https://mangadex.org/chapter/{chapter_id}",
            "cover_url": cover_url,
            "synopsis": synopsis,
            "status": status,
            "genres": genres
        }
    
    except requests.exceptions.Timeout:
        print(f"[API Error] ดึงข้อมูล {manga_title} หมดเวลา (MangaDex ตอบกลับช้า)")
        return None
    except Exception as e:
        print(f"[API Error] ดึงข้อมูล {manga_title} ไม่สำเร็จ: {e}")
        return None

def send_discord_alert(api_data):
    if not WEBHOOK_CONFIGS: return
    current_time = datetime.datetime.now().strftime("%a, %d %b %Y %H:%M:%S +0700")
    
    embed = {
        "title": f"{api_data['official_title']}",
        "url": api_data['read_url'],
        "description": f"**เรื่องย่อ:** _{api_data['synopsis']}_\n\n **[คลิกที่นี่เพื่อเข้าไปอ่านตอนใหม่!]({api_data['read_url']})**",
        "color": 16744192,
        "fields": [
            {"name": "ตอนที่ (Chapter)", "value": f"**{api_data['chapter']}**\n_{api_data['chapter_title']}_", "inline": True},
            {"name": "ภาษา (Language)", "value": f" {api_data['language']}", "inline": True},
            {"name": "สถานะ (Status)", "value": f" {api_data['status']}", "inline": True},
            {"name": "หมวดหมู่ (Genres)", "value": f" `{api_data['genres']}`", "inline": False}
        ],
        "image": {"url": api_data['cover_url']},
        "footer": {"text": f"Source: MangaDex API | เผยแพร่: {current_time}"}
    }
    
    for config in WEBHOOK_CONFIGS:
        webhook_url = config.get("url")
        if webhook_url:
            try:
                requests.post(webhook_url, json={"embeds": [embed]}, timeout=5)
            except: pass

def send_email_alert(api_data, subscribers):
    if not subscribers:
        return
    sender_email, app_password = get_email_credentials()
    if not sender_email or not app_password:
        return
        
    receiver_emails = subscribers

    html_body = f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #333;">
        <h2 style="color: #2c3e50;">ตอนใหม่มาแล้ว!</h2>
        <p>เรื่อง: <strong>{api_data['official_title']}</strong></p>
        <p>ตอนล่าสุด: <strong>{api_data['chapter']}</strong> ({api_data['chapter_title']})</p>
        <p>สถานะ: {api_data['status']}</p>
        <p>คลิกอ่านที่นี่: <a href="{api_data['read_url']}">{api_data['read_url']}</a></p>
        <div style="margin-top: 15px;">
            <img src="{api_data['cover_url']}" alt="Manga Cover" style="max-width: 250px; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.2);">
        </div>
      </body>
    </html>
    """

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, app_password)
        
        for receiver_email in receiver_emails:
            msg = MIMEMultipart('alternative')
            msg['From'] = sender_email
            msg['To'] = receiver_email
            msg['Subject'] = f"มังงะตอนใหม่! {api_data['official_title']} ตอนที่ {api_data['chapter']}"
            msg.attach(MIMEText(html_body, 'html', 'utf-8'))
            
            server.sendmail(sender_email, receiver_email, msg.as_string())
            
        server.quit()
        print(f"[Email] ส่งอีเมลแจ้งเตือนมังงะ {api_data['official_title']} ให้ผู้ใช้ {len(receiver_emails)} คน สำเร็จ!")
    except Exception as e:
        print(f"[Email Error] เกิดข้อผิดพลาดในการส่งอีเมลกลุ่ม: {e}")

def broadcast_tcp_push(official_title, chapter, subscribers):
    push_packet = protocol.create_packet(protocol.OP_PUSH, {
        "manga_name": official_title,
        "chapter": chapter
    })
    dead_clients = []
    for addr, sock in CLIENTS.items():
        client_email = CLIENT_EMAILS.get(addr)
        if client_email and client_email not in subscribers:
            continue
        try: sock.sendall(push_packet)
        except: dead_clients.append(addr)
    for addr in dead_clients:
        del CLIENTS[addr]
        if addr in CLIENT_EMAILS:
            del CLIENT_EMAILS[addr]

#ฟังก์ชันหลักที่ทำหน้าที่วิ่งไปหา API (แยกออกมาเพื่อให้เรียกใช้ได้ทั้งตอนพิมพ์ และตอนวนลูป)
def process_manga_task(manga_name):
    print(f"[API Task] กำลังเช็คข้อมูลเรื่อง: {manga_name}...")
    api_data = fetch_real_manga_data(manga_name)
    
    db = load_db()
    if manga_name not in db["manga_list"]: return
    
    # อัปเดตเวลาที่เช็คล่าสุดทันที (แม้จะดึงล้มเหลวก็ควรอัปเดต จะได้ไม่โดนเว็บแบนเพราะยิงรัวๆ)
    db["manga_list"][manga_name]["last_checked"] = time.time()
    
    subscribers = db["manga_list"][manga_name].get("subscribers", [])
    
    if api_data and api_data["chapter"] is not None:
        try:
            current_ch = float(api_data["chapter"])
            saved_ch = float(db["manga_list"][manga_name].get("latest_chapter", 0))
            
            if current_ch > saved_ch:
                print(f"[Alert] ตรวจพบตอนใหม่! {api_data['official_title']} ตอนที่ {api_data['chapter']}")
                db["manga_list"][manga_name]["latest_chapter"] = current_ch
                save_db(db)
                
                send_discord_alert(api_data) # แจ้งเข้า Discord (ของเดิม)
                send_email_alert(api_data, subscribers)   # ✨ เติมบรรทัดนี้เข้าไป เพื่อยิงเข้าอีเมล!
                broadcast_tcp_push(api_data["official_title"], api_data["chapter"], subscribers) # แจ้งเข้าหน้าเว็บ/จอดำ
            else:
                save_db(db) # เซฟแค่เวลา last_checked อย่างเดียว
        except ValueError:
            save_db(db)
    else:
        save_db(db)

def api_polling_worker():
    """ระบบตรวจเช็คเบื้องหลัง (วนเช็คทุกๆ 10 วินาที ว่าเรื่องไหนหมดเวลา 1 ชม. แล้วบ้าง)"""
    print(f"[Worker] เริ่มระบบ Background Polling (ตรวจสอบดีเลย์รายเรื่อง)")
    while True:
        time.sleep(10) # ให้ Loop ตื่นมาเช็คทุก 10 วิ (ไม่กินสเปคคอม)
        db = load_db()
        now = time.time()
        
        for manga_name, info in db.get("manga_list", {}).items():
            last_checked = info.get("last_checked", 0)
            
            #ถ้าเวลาปัจจุบัน ห่างจากเวลาที่เช็คล่าสุด มากกว่า 3600 วินาที (1 ชั่วโมง) ให้เริ่มดึงข้อมูล
            if now - last_checked >= 3600:
                # โยนเข้า Thread แยกไปทำ เพื่อไม่ให้ Block การเช็คเรื่องอื่นๆ
                threading.Thread(target=process_manga_task, args=(manga_name,), daemon=True).start()

if __name__ == "__main__":
    print("=== Starting Manga Tracker Server ===")
    threading.Thread(target=udp_listener, daemon=True).start()
    threading.Thread(target=tcp_server, daemon=True).start()
    threading.Thread(target=api_polling_worker, daemon=True).start()
    
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        print("\n[Server] Shutting down...")