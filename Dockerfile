# ใช้ Python Image แบบตัวเล็ก (Slim) เพื่อประหยัดเนื้อที่
FROM python:3.9-slim

# กำหนดโฟลเดอร์ทำงานใน Container อยู่ที่ root (/) ไม่ต้องกำหนด
# WORKDIR /blackjack

# ก๊อปปี้ไฟล์ requirements.txt เข้าไปก่อน (เพื่อทำ caching)
COPY requirements.txt .

# ลง Library ตามที่ระบุ
RUN pip install --no-cache-dir -r requirements.txt

# ก๊อปปี้ไฟล์ทั้งหมด (app.py, templates, etc.) เข้าไปใน Container
COPY . .

# เปิด Port 5000
EXPOSE 5000

# คำสั่งที่จะรันเมื่อเปิด Container
CMD ["python", "app.py"]

# 1.สร้าง Image (Build)
# docker build -t blackjack-app .

# 2.Run
# docker run -p 5000:5000 blackjack-app