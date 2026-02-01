from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

# ตัวแปร Global สำหรับเก็บแต้ม (ในระบบจริงอาจใช้ Database หรือ Session)
current_count = 0

@app.route('/')
def index():
    # ส่งค่าเริ่มต้นไปแสดงผลครั้งแรก
    return render_template('home.html', count=current_count)

@app.route('/update_count', methods=['POST'])
def update_count():
    global current_count
    
    # 1. รับข้อมูล JSON ที่ส่งมาจาก JavaScript
    data = request.get_json()
    card_value = data.get('card') # ดึงค่า 'card' ออกมา

    # 2. คำนวณตามสูตร Hi-Lo Strategy
    # ไพ่แต้มต่ำ (2-6) ให้บวก 1
    if card_value in ['2', '3', '4', '5', '6']:
        current_count += 1
    # ไพ่แต้มสูง (10, J, Q, K, A) ให้ลบ 1
    elif card_value in ['10', 'J', 'Q', 'K', 'A']:
        current_count -= 1
    # ไพ่กลาง (7, 8, 9) ไม่เปลี่ยนแปลงค่า (0)

    # 3. ส่งผลลัพธ์กลับไปเป็น JSON (ไม่ใช่ HTML)
    return jsonify({'new_count': current_count})

@app.route('/reset', methods=['POST'])
def reset_count():
    global current_count
    current_count = 0
    return jsonify({'new_count': current_count})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)