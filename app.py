from flask import Flask, render_template, request, jsonify, session
from markov_engine import MarkovBlackjack
import os

app = Flask(__name__)

# ตั้งค่า Secret Key สำหรับเข้ารหัส Session (จำเป็น)
app.secret_key = os.urandom(24)

# Helper function เพื่อดึง State ปัจจุบันจาก Session หรือสร้างใหม่
def get_game_state():
    if 'game_state' not in session:
        session['game_state'] = {
            'count': 0,
            'removed_L': 0, # Low cards (2-6)
            'removed_M': 0, # Mid cards (7-9)
            'removed_H': 0, # High cards (10-A)
            'history': []
        }
    return session['game_state']

@app.route('/')
def index():
    state = get_game_state()
    return render_template('home.html', count=state['count'])

@app.route('/update_count', methods=['POST'])
def update_count():
    data = request.get_json()
    card_value = data.get('card')
    
    # ดึง State จาก Session ของผู้ใช้นั้นๆ
    state = get_game_state()
    
    player_total = data.get('player_total', 0)
    is_soft = data.get('is_soft', False)
    dealer_upcard = data.get('dealer_upcard', None)
    
    # 1. อัปเดตการนับไพ่
    card_type = None
    if card_value in ['2', '3', '4', '5', '6']:
        state['count'] += 1
        state['removed_L'] += 1
        card_type = 'L'
    elif card_value in ['10', 'J', 'Q', 'K', 'A']:
        state['count'] -= 1
        state['removed_H'] += 1
        card_type = 'H'
    elif card_value in ['7', '8', '9']:
        state['removed_M'] += 1
        card_type = 'M'

    # บันทึก History
    state['history'].append({
        'card': card_value,
        'type': card_type
    })
    
    # บันทึกค่ากลับลง Session (สำคัญมาก เพราะ Dict ใน Session อาจไม่อัปเดตอัตโนมัติถ้าแก้ไข nested object)
    session['game_state'] = state
    session.modified = True 

    # 2. คำนวณ Markov Analysis
    ev_results = {}
    best_move = "Wait"

    if player_total > 0 and dealer_upcard is not None:
        engine = MarkovBlackjack(
            decks=6,
            removed_L=state['removed_L'],
            removed_M=state['removed_M'],
            removed_H=state['removed_H']
        )
        
        try:
            dealer_probs = engine.get_dealer_probs(int(dealer_upcard))
            ev_results = engine.solve_hand(int(player_total), is_soft, dealer_probs)
            if ev_results:
                best_move = max(ev_results, key=ev_results.get)
        except Exception as e:
            print(f"Calculation Error: {e}")
            ev_results = {"error": "calc_failed"}

    return jsonify({
        'new_count': state['count'],
        'ev_results': ev_results,
        'best_move': best_move
    })

@app.route('/undo', methods=['POST'])
def undo_last_move():
    state = get_game_state()

    if not state['history']:
        return jsonify({'status': 'empty', 'new_count': state['count']})

    last_move = state['history'].pop()
    card_type = last_move['type']

    if card_type == 'L':
        state['count'] -= 1
        state['removed_L'] -= 1
    elif card_type == 'H':
        state['count'] += 1
        state['removed_H'] -= 1
    elif card_type == 'M':
        state['removed_M'] -= 1
        
    session['game_state'] = state
    session.modified = True

    return jsonify({'status': 'success', 'new_count': state['count']})

@app.route('/reset', methods=['POST'])
def reset_count():
    # ล้าง Session และสร้างใหม่
    session.pop('game_state', None)
    return jsonify({'new_count': 0})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)