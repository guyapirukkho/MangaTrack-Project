import struct
import json

# รหัสคำสั่ง (OpCodes)
OP_REQ_SUB = 0x01   # ขอ Subscribe
OP_RES_OK = 0x02    # ยืนยันสำเร็จ
OP_REQ_REGISTER = 0x03 # สมัครสมาชิก
OP_REQ_LOGIN = 0x04    # เข้าสู่ระบบ
OP_RES_ERR = 0x05   # เกิดข้อผิดพลาด
OP_REQ_LOGOUT = 0x06   # ออกจากระบบ
OP_REQ_SYNC_UP = 0x07  # ซิงค์ข้อมูลขึ้น Server
OP_PING = 0x08      # เช็คสถานะ
OP_PONG = 0x09      # ตอบกลับสถานะ
OP_REQ_SYNC_DOWN = 0x0A # ขอโหลดข้อมูลจาก Server
OP_REQ_TERM_CONNECT = 0x0B # แจ้งการเชื่อมต่อจาก Terminal
OP_PUSH = 0x99      # แจ้งเตือนตอนใหม่จาก Server

def create_packet(opcode, data_dict=None):
    """แพ็คข้อมูล Dictionary ให้กลายเป็น Byte แบบมี Header"""
    if data_dict:
        payload = json.dumps(data_dict).encode('utf-8')
    else:
        payload = b''
    
    length = len(payload)
    # Format: ! = Network Byte Order, B = 1 Byte (OpCode), I = 4 Bytes (Length)
    header = struct.pack('!BI', opcode, length)
    return header + payload

def parse_header(header_bytes):
    """แกะ Header ออกมาดู OpCode และขนาดของ Payload"""
    if len(header_bytes) < 5:
        return None, 0
    opcode, length = struct.unpack('!BI', header_bytes)
    return opcode, length