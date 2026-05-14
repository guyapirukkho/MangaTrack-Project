
import asyncio
import json
import protocol
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, Dict, Any



class SubscribeRequest(BaseModel):
    manga_name: str
    email: Optional[str] = None

class UserRegister(BaseModel):
    username: str
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class UserLogout(BaseModel):
    email: str

class SyncUpRequest(BaseModel):
    email: str
    sync_data: Dict[str, Any]

class SyncDownRequest(BaseModel):
    email: str



import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

def send_subscription_email(to_email: str, manga_name: str):
    env_vars = {}
    if os.path.exists("EMAILUSER.env"):
        with open("EMAILUSER.env", 'r', encoding='utf-8') as f:
            for line in f:
                if '=' in line:
                    k, v = line.split('=', 1)
                    env_vars[k.strip()] = v.strip()
                    
    sender_email = env_vars.get("USER", "GUYKUNGTH2@GMAIL.COM")
    sender_password = env_vars.get("PASSWORD", "kkwo pipn rblk lnqg")
    
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = to_email
    msg['Subject'] = f"ยืนยันการติดตามมังงะ: {manga_name}"
    
    body = f"สวัสดีครับ,\n\nระบบได้บันทึกการติดตามมังงะเรื่อง '{manga_name}' ของคุณไว้ในระบบ MangaTrack Pro เรียบร้อยแล้ว!\n\nเมื่อมีตอนใหม่ล่าสุดอัปเดตเข้ามา เราจะแจ้งเตือนให้คุณทราบทันทีครับ\n\nขอให้สนุกกับการอ่านมังงะครับ!\nทีมงาน MangaTrack Pro"
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        text = msg.as_string()
        server.sendmail(sender_email, to_email, text)
        server.quit()
        print(f"[Email] ส่งอีเมลแจ้งติดตาม {manga_name} ไปยัง {to_email} สำเร็จ")
    except Exception as e:
        print(f"[Email] Failed to send email to {to_email}: {e}")




fake_users: dict[str, dict] = {}
manga_updates_queue: list[dict] = []

# WebSocket connection pool
ws_clients: list[WebSocket] = []
ws_lock = asyncio.Lock()




async def tcp_relay_task():
    """
    เชื่อมต่อ server.py ผ่าน TCP (local) แล้วรอรับ OP_PUSH
    เมื่อได้รับ → กระจายไปยัง WebSocket clients ทุกคน และใส่เข้า SSE queue
    ถ้าหลุดการเชื่อมต่อ → รอ 5 วิแล้วลองใหม่อัตโนมัติ
    """
    while True:
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection("127.0.0.1", 5001),
                timeout=5.0
            )
            print("[Relay] เชื่อมต่อ TCP server สำเร็จ — รอรับ PUSH...")

            while True:
                header = await reader.readexactly(5)
                opcode, length = protocol.parse_header(header)
                payload = await reader.readexactly(length) if length > 0 else b""

                if opcode == protocol.OP_PUSH:
                    data = json.loads(payload.decode("utf-8"))
                    # ใส่เข้า SSE queue (สำหรับ browser SSE)
                    manga_updates_queue.append(data)
                    # ส่งให้ WebSocket clients ทุกคน
                    await broadcast_ws({"type": "push", **data})
                    print(f"[Relay] PUSH → {len(ws_clients)} WS clients: {data.get('manga_name')}")

        except asyncio.IncompleteReadError:
            print("[Relay] TCP server ปิดการเชื่อมต่อ")
        except ConnectionRefusedError:
            print("[Relay] ยังเชื่อมต่อ TCP server ไม่ได้ — รอ 5 วิ...")
        except Exception as e:
            print(f"[Relay] Error: {e} — รอ 5 วิแล้วลองใหม่")

        await asyncio.sleep(5)


async def broadcast_ws(data: dict):
    """ส่งข้อมูลไปยัง WebSocket clients ทุกคน พร้อม cleanup ตัวที่ตายแล้ว"""
    if not ws_clients:
        return
    msg = json.dumps(data, ensure_ascii=False)
    async with ws_lock:
        dead = []
        for ws in ws_clients:
            try:
                await ws.send_text(msg)
            except Exception:
                dead.append(ws)
        for ws in dead:
            ws_clients.remove(ws)



async def tcp_subscribe(manga_name: str) -> bool:
    """ส่ง OP_REQ_SUB ไปยัง server.py แบบ async — คืน True ถ้าสำเร็จ"""
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection("127.0.0.1", 5001),
            timeout=5.0
        )
        packet = protocol.create_packet(protocol.OP_REQ_SUB, {"manga_name": manga_name})
        writer.write(packet)
        await writer.drain()
        await asyncio.wait_for(reader.read(1024), timeout=5.0)  # รอ ACK
        writer.close()
        await writer.wait_closed()
        return True
    except Exception as e:
        print(f"[Bridge] subscribe '{manga_name}' ล้มเหลว: {e}")
        return False

async def tcp_auth_request(opcode: int, data: dict):
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection("127.0.0.1", 5001),
            timeout=5.0
        )
        packet = protocol.create_packet(opcode, data)
        writer.write(packet)
        await writer.drain()
        
        response = await asyncio.wait_for(reader.read(1024), timeout=5.0)
        writer.close()
        await writer.wait_closed()
        
        if response:
            res_opcode, res_length = protocol.parse_header(response[:5])
            res_payload = response[5:]
            res_data = json.loads(res_payload.decode('utf-8'))
            return res_opcode, res_data
        return None, None
    except Exception as e:
        print(f"[Bridge] auth request ล้มเหลว: {e}")
        return None, None



@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(tcp_relay_task())
    print("[App] tcp_relay_task เริ่มทำงานแล้ว")
    yield
    task.cancel()

app = FastAPI(title="Manga Tracking API", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    """
    Client เชื่อมต่อผ่าน ws://yourserver/ws หรือ wss://yourserver/ws
    รับ: {"type": "subscribe", "manga_name": "..."}
    ส่ง: {"type": "ok"|"error", "msg": "..."} และ {"type": "push", ...}
    """
    await ws.accept()
    async with ws_lock:
        ws_clients.append(ws)
    print(f"[WS] client เชื่อมต่อ | รวม {len(ws_clients)} คน")

    try:
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await ws.send_text(json.dumps({"type": "error", "msg": "JSON ไม่ถูกต้อง"}))
                continue

            t = msg.get("type", "")

            if t == "subscribe":
                manga_name = msg.get("manga_name", "").strip()
                if not manga_name:
                    await ws.send_text(json.dumps({"type": "error", "msg": "ต้องระบุ manga_name"}))
                    continue
                success = await tcp_subscribe(manga_name)
                await ws.send_text(json.dumps({
                    "type": "ok" if success else "error",
                    "msg": f"ลงทะเบียนติดตาม '{manga_name}' แล้ว!" if success
                           else "ไม่สามารถเชื่อมต่อ server.py ได้ — ตรวจสอบว่ารัน server.py อยู่"
                }))

            elif t == "ping":
                await ws.send_text(json.dumps({"type": "pong"}))

    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"[WS] Error: {e}")
    finally:
        async with ws_lock:
            if ws in ws_clients:
                ws_clients.remove(ws)
        print(f"[WS] client ออกไปแล้ว | เหลือ {len(ws_clients)} คน")




@app.post("/api/auth/register")
async def register(user: UserRegister):
    opcode, res_data = await tcp_auth_request(protocol.OP_REQ_REGISTER, {
        "username": user.username,
        "email": user.email,
        "password": user.password
    })
    
    if opcode == protocol.OP_RES_OK:
        return {"message": "Registered successfully", "token": res_data.get("token")}
    else:
        raise HTTPException(status_code=400, detail=res_data.get("detail", "Registration failed"))

@app.post("/api/auth/login")
async def login(credentials: UserLogin):
    opcode, res_data = await tcp_auth_request(protocol.OP_REQ_LOGIN, {
        "email": credentials.email,
        "password": credentials.password
    })
    
    if opcode == protocol.OP_RES_OK:
        return {"message": "Login successful", "token": res_data.get("token")}
    else:
        raise HTTPException(status_code=401, detail=res_data.get("detail", "Invalid credentials"))

@app.post("/api/auth/logout")
async def logout(user: UserLogout):
    await tcp_auth_request(protocol.OP_REQ_LOGOUT, {"email": user.email})
    return {"message": "Logged out successfully"}


@app.post("/api/subscribe")
async def subscribe_manga(req: SubscribeRequest, background_tasks: BackgroundTasks):
    """HTTP bridge สำหรับ web UI"""
    success = await tcp_subscribe(req.manga_name)
    if success:
        if req.email:
            background_tasks.add_task(send_subscription_email, req.email, req.manga_name)
        return {"status": "success", "message": f"ลงทะเบียน '{req.manga_name}' แล้ว"}
    return {"status": "error", "message": "ไม่สามารถเชื่อมต่อ server.py ได้"}

@app.post("/api/sync/save")
async def sync_save(req: SyncUpRequest):
    res = await tcp_auth_request(protocol.OP_REQ_SYNC_UP, {"email": req.email, "sync_data": req.sync_data})
    return res

@app.post("/api/sync/load")
async def sync_load(req: SyncDownRequest):
    res = await tcp_auth_request(protocol.OP_REQ_SYNC_DOWN, {"email": req.email})
    return res


@app.get("/api/stream/updates")
async def sse_updates():
    """Server-Sent Events สำหรับ browser"""
    async def generator():
        last = len(manga_updates_queue)
        while True:
            if len(manga_updates_queue) > last:
                for item in manga_updates_queue[last:]:
                    yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n"
                last = len(manga_updates_queue)
            await asyncio.sleep(2)

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/health")
async def health():
    return {
        "status": "healthy",
        "ws_clients_connected": len(ws_clients),
        "registered_users": len(fake_users),
        "pending_updates": len(manga_updates_queue),
    }


@app.get("/")
async def serve_dashboard():
    try:
        # ใช้ HTMLResponse เพื่อส่งไฟล์ index.html
        with open("index.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse("<h1>Error</h1><p>ไม่พบไฟล์ index.html ในโฟลเดอร์หลัก</p>", status_code=404)



import os

if os.path.exists("style.css"):

    app.mount("/static", StaticFiles(directory="."), name="static")
    print("[App] Static files mounted successfully")
else:
    print("[Warning] ไม่พบไฟล์ style.css ในโฟลเดอร์ปัจจุบัน")

