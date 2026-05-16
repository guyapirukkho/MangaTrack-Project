มือการใช้งานระบบ MangaTrack

ระบบ MangaTrack เป็นแอปพลิเคชันสำหรับติดตามการอัปเดตมังงะเรื่องโปรด 
Client-Server โดยมี Web Application (FastAPI)  และมี TCP Server (Python Socket) คอยรันอยู่เบื้องหลังเพื่อดึงข้อมูลจาก API

1. การเตรียมความพร้อมก่อนรันโปรแกรม
1.1 ติดตั้ง Python ในเครื่องให้เรียบร้อย 
1.2 เปิด Terminal หรือ Command Prompt ในโฟลเดอร์ของโปรเจกต์
1.3 ติดตั้งไลบรารี (Packages) ที่จำเป็นทั้งหมด โดยก๊อปปี้คำสั่งนี้ไปวางแล้วกด Enter:

    pip install fastapi uvicorn requests python-dotenv websockets

(คำอธิบาย: ใช้ fastapi, uvicorn และ websockets สำหรับทำเว็บเซิร์ฟเวอร์, requests สำหรับดึงข้อมูล API และ python-dotenv สำหรับอ่านไฟล์ .env)

1.4 (ทางเลือก) การตั้งค่าอีเมลสำหรับแจ้งเตือน:
    - ให้สร้างหรือแก้ไขไฟล์ชื่อ "EMAILUSER.env" 
    - ใส่ข้อมูลอีเมล Gmail และ App Password ของคุณลงไปตามรูปแบบนี้:
      USER=your_email@gmail.com
      PASSWORD=your_app_password
    *(ถ้าไม่ตั้งค่า ระบบก็ยังทำงานได้ปกติแค่ไม่ส่งอีเมล)*
2. ขั้นตอนการรันเซิร์ฟเวอร์ (ต้องรัน 2 ตัวคู่กัน)
เนื่องจากระบบนี้ใช้สถาปัตยกรรมที่แยกส่วนการทำงานกันชัดเจน คุณต้องเปิด Terminal ขึ้นมา "2 หน้าต่าง"

รัน Backend Core Server
ใช้สำหรับรับส่งข้อมูล TCP, บันทึกฐานข้อมูล และทำงานเบื้องหลัง (Background Worker) ไปดึงข้อมูล MangaDex API
- คำสั่งรัน:
  python server.py
- (เมื่อรันสำเร็จจะขึ้นข้อความว่า "Starting Manga Tracker Server")

รัน Web Server (FastAPI)
ใช้สำหรับให้บริการหน้าเว็บไซต์ (UI) และจัดการ WebSocket ให้กับผู้ใช้งาน
- คำสั่งรัน:
  uvicorn main:app --reload --host 0.0.0.0 --port 8000
- (เมื่อรันสำเร็จจะขึ้นข้อความว่า "Application startup complete.")

3. การเข้าใช้งานเว็บไซต์

3.1 เปิดเว็บเบราว์เซอร์ (Google Chrome, Edge หรืออื่นๆ)
3.2 พิมพ์ URL บนช่องค้นหา: 
    http://localhost:8000  (หรือ http://127.0.0.1:8000)
    
3.3 ขั้นตอนการใช้งานบนเว็บ:
    - กดปุ่ม "สมัครสมาชิก" (Register) ที่มุมบนขวา และกรอกข้อมูลให้ครบถ้วน
    - เมื่อสมัครสำเร็จ ให้ทำการ "เข้าสู่ระบบ" (Login)
    - ที่ช่องค้นหา "Manga Name" ให้พิมพ์ชื่อการ์ตูนที่ต้องการติดตาม (ชื่อภาษาอังกฤษ) 
      ตัวอย่างเช่น: One Piece, Naruto, Jujutsu Kaisen, Oshi no Ko
    - กดปุ่ม "Subscribe" เพื่อบันทึกลงระบบ
    - เมื่อเว็บตรวจพบตอนใหม่ ระบบจะแจ้งเตือนแบบ Real-time บนหน้าเว็บ และส่งอีเมลแจ้งเตือนไปยังอีเมลที่คุณใช้สมัครสมาชิก
    
4. วิธีปิดการทำงานของระบบ

- ไปที่หน้าต่าง Terminal ทั้ง 2 หน้าต่าง
- กดปุ่ม "Ctrl + C" บนคีย์บอร์ด

5.ถ้าอยากใช้การแจ้งเตือน DISCORD ต้องสร้าง ลิงค์ในเว็บ https://discohook.org/
 5.1 แล้วสร้างไฟล์ MANGA1.env แล้วใส่ ลิงค์เอา Webhook URL มาใส่
 5.2 สร้างตัว WEBHOOK ใน DISCORD คัดลอก URL Webhook
