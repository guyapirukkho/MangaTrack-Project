
import socket
import threading
import time
import protocol
import json
import sys


# WebSocket mode — ใช้เมื่อต้องการเชื่อมต่อข้ามเครือข่าย

class MangaClientWS:
    def __init__(self, url: str):
        self.url = url
        self.ws = None
        self.is_connected = False

    def connect(self) -> bool:
        try:
            import websocket  
        except ImportError:
            print("[Error] ต้องติดตั้ง library ก่อน: pip install websocket-client")
            return False

        def on_message(ws, message):
            try:
                data = json.loads(message)
                t = data.get("type")
                if t == "push":
                    print(f"\n\n[REAL-TIME ALERT] มังงะอัปเดต!")
                    print(f"เรื่อง: {data['manga_name']} | ตอนที่: {data['chapter']}")
                    print("> ", end="", flush=True)
                elif t == "ok":
                    print(f"\n[Server Reply] {data['msg']}")
                    print("> ", end="", flush=True)
                elif t == "error":
                    print(f"\n[Server Reply] {data['msg']}")
                    print("> ", end="", flush=True)
                elif t == "pong":
                    pass  
            except Exception as e:
                print(f"\n[Error] parse message: {e}")

        def on_open(ws):
            self.is_connected = True
            print("[System] เชื่อมต่อ WebSocket สำเร็จ!\n")

        def on_close(ws, code, msg):
            self.is_connected = False
            print("\n[System] ตัดการเชื่อมต่อจากเซิร์ฟเวอร์แล้ว")

        def on_error(ws, error):
            print(f"\n[System] WebSocket Error: {error}")

        self.ws = websocket.WebSocketApp(
            self.url,
            on_message=on_message,
            on_open=on_open,
            on_close=on_close,
            on_error=on_error,
        )

        # รัน WebSocket loop ใน background thread
        threading.Thread(
            target=self.ws.run_forever,
            kwargs={"ping_interval": 30, "ping_timeout": 10},
            daemon=True,
        ).start()

        # รอให้เชื่อมต่อสำเร็จ (timeout 10 วิ)
        for _ in range(20):
            if self.is_connected:
                return True
            time.sleep(0.5)

        print("[System] หมดเวลารอเชื่อมต่อ (10 วิ)")
        return False

    def term_connect(self, email: str):
        if self.ws and self.is_connected:
            self.ws.send(json.dumps({"type": "term_connect", "email": email}))

    def subscribe(self, manga_name: str, email: str = None):
        if self.ws and self.is_connected:
            payload = {"type": "subscribe", "manga_name": manga_name}
            if email:
                payload["email"] = email
            self.ws.send(json.dumps(payload))
        else:
            print("[Error] ยังไม่ได้เชื่อมต่อ")



# TCP mode — ใช้ใน LAN 

class MangaClient:
    def __init__(self):
        self.server_ip = None
        self.tcp_socket = None
        self.is_connected = False

    def discover_server(self) -> bool:
        """ใช้ UDP Broadcast หา Server ใน LAN"""
        print("[System] กำลังค้นหาเซิร์ฟเวอร์ในเครือข่าย...")
        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        udp.settimeout(3.0)

        try:
            udp.sendto(b"MAP_DISCOVER", ("<broadcast>", 5000))
            data, addr = udp.recvfrom(1024)
            if data == b"MAP_SERVER_ACK":
                self.server_ip = addr[0]
                print(f"[System] พบเซิร์ฟเวอร์ที่ IP: {self.server_ip}")
                return True
        except socket.timeout:
            print("\n[System] ค้นหาอัตโนมัติไม่พบ (หมดเวลา 3 วิ)")
            print("[System] กรุณาพิมพ์ IP ของเซิร์ฟเวอร์: ", end="", flush=True)
            manual_ip = input().strip()
            if manual_ip:
                self.server_ip = manual_ip
                return True
        return False

    def connect_tcp(self):
        """เชื่อมต่อ TCP และเริ่ม receive + heartbeat loop"""
        self.tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcp_socket.connect((self.server_ip, 5001))
        self.is_connected = True
        print("[System] เชื่อมต่อ TCP สำเร็จ!\n")
        threading.Thread(target=self._receive_loop, daemon=True).start()
        threading.Thread(target=self._heartbeat_loop, daemon=True).start()

    def _receive_loop(self):
        while self.is_connected:
            try:
                header = self.tcp_socket.recv(5)
                if not header:
                    break
                opcode, length = protocol.parse_header(header)
                payload = b""
                while len(payload) < length:
                    chunk = self.tcp_socket.recv(length - len(payload))
                    if not chunk:
                        break
                    payload += chunk

                if opcode == protocol.OP_PONG:
                    pass
                elif opcode == protocol.OP_RES_OK:
                    data = json.loads(payload.decode())
                    print(f"\n[Server Reply] {data['msg']}")
                    print("> ", end="", flush=True)
                elif opcode == protocol.OP_PUSH:
                    data = json.loads(payload.decode())
                    print(f"\n\n[REAL-TIME ALERT] มังงะอัปเดต!")
                    print(f"เรื่อง: {data['manga_name']} | ตอนที่: {data['chapter']}")
                    print("> ", end="", flush=True)
            except Exception:
                break

        print("\n[System] ตัดการเชื่อมต่อจากเซิร์ฟเวอร์แล้ว")
        self.is_connected = False

    def _heartbeat_loop(self):
        while self.is_connected:
            time.sleep(30)
            try:
                self.tcp_socket.sendall(protocol.create_packet(protocol.OP_PING))
            except Exception:
                break

    def term_connect(self, email: str):
        packet = protocol.create_packet(protocol.OP_REQ_TERM_CONNECT, {"email": email})
        self.tcp_socket.sendall(packet)

    def subscribe(self, manga_name: str, email: str = None):
        payload = {"manga_name": manga_name}
        if email:
            payload["email"] = email
        packet = protocol.create_packet(protocol.OP_REQ_SUB, payload)
        self.tcp_socket.sendall(packet)




if __name__ == "__main__":
    print("=== Manga Tracker CLI ===")
    user_email = input("กรุณาใส่อีเมลของคุณเพื่อใช้งาน: ").strip()

    use_ws = len(sys.argv) > 1 and sys.argv[1].startswith(("ws://", "wss://"))

    if use_ws:
        ws_url = sys.argv[1]
        print(f"[System] โหมด WebSocket — เชื่อมต่อไปที่ {ws_url}")
        client = MangaClientWS(ws_url)
        if not client.connect():
            sys.exit(1)
        if user_email:
            client.term_connect(user_email)
    else:
        print("[System] โหมด TCP (LAN)")
        print("[Tip] ใช้งานข้ามเน็ตได้ด้วย: python client.py ws://IP:8000/ws")
        client = MangaClient()
        if not client.discover_server():
            sys.exit(1)
        client.connect_tcp()
        if user_email:
            client.term_connect(user_email)

    print("\nพิมพ์ชื่อการ์ตูนที่ต้องการติดตาม (หรือพิมพ์ 'exit' เพื่อออก)\n")

    while client.is_connected:
        try:
            cmd = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if cmd.lower() == "exit":
            break
        if cmd:
            client.subscribe(cmd, user_email)
