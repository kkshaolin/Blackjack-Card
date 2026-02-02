import numpy as np

class MarkovBlackjack:
    def __init__(self, decks=6, removed_L=0, removed_M=0, removed_H=0):
        # ตั้งค่าพื้นฐานตามเอกสาร Section 4.1
        self.decks = decks
        self.total_cards = 52 * decks
        
        # จำนวนไพ่เริ่มต้น
        self.cards = {
            'low': 20 * decks - removed_L,   # 2, 3, 4, 5, 6
            'mid': 12 * decks - removed_M,   # 7, 8, 9
            'high': 20 * decks - removed_H   # 10, J, Q, K, A (Note: Aแยกคิดได้ แต่ในระบบ HLI รวม A เป็น High)
        }
        
        # ปรับละเอียดสำหรับไพ่แต่ละใบเพื่อใช้คำนวณความน่าจะเป็น d(i)
        # Low (2-6): 5 ranks
        # Mid (7-9): 3 ranks
        # 10s (10-K): 4 ranks
        # A: 1 rank
        
        # จำนวนไพ่ที่เหลือจริง
        self.remaining = sum(self.cards.values())
        if self.remaining <= 0: self.remaining = 1 # Prevent div by zero

        # คำนวณ d(i) ตามสมการใน Section 4.1
        # d(2)..d(6)
        prob_low_per_rank = (self.cards['low'] / 5) / self.remaining
        # d(7)..d(9)
        prob_mid_per_rank = (self.cards['mid'] / 3) / self.remaining
        # d(10)
        # Note: High ในระบบนับไพ่รวม A ด้วย แต่ในการเล่น A มีค่าต่างหาก
        # เราต้องแยก A ออกจาก High ในแง่ Rank แต่ใช้สัดส่วนคงเหลือจากกลุ่ม High
        # สมมติการกระจายตัวสม่ำเสมอในกลุ่ม High
        total_high_group = self.cards['high']
        prob_10 = (total_high_group * (4/5)) / self.remaining # 10, J, Q, K
        prob_A = (total_high_group * (1/5)) / self.remaining  # A

        self.probs = {}
        for i in range(2, 7): self.probs[i] = prob_low_per_rank
        for i in range(7, 10): self.probs[i] = prob_mid_per_rank
        self.probs[10] = prob_10
        self.probs[11] = prob_A # 11 represents Ace

    def get_dealer_probs(self, upcard_val):
        """
        คำนวณการกระจายตัวของสถานะจบของเจ้ามือ (Absorbing States)
        เทียบเท่ากับการคำนวณแถวของ Matrix D^17 ในเอกสาร Section 3.2
        """
        memo = {}

        def solve_dealer(current_val, is_soft):
            state_key = (current_val, is_soft)
            if state_key in memo: return memo[state_key]

            # กฎเจ้ามือ: จั่วที่ <= 16, หยุดที่ >= 17 (สมมติ Stand on Soft 17)
            if current_val > 21:
                return {'bust': 1.0}
            
            # Dealer stands
            if current_val >= 17:
                # ถ้า Soft 17 แล้วกฎให้ Hit ต้องแก้ตรงนี้ แต่มาตรฐานคือ Stand
                final_val = current_val
                if is_soft and current_val <= 21: # Soft hand check again
                     pass # Soft 17-21 is valid stand
                elif is_soft and current_val > 21:
                     # กรณี Soft แล้วเกิน 21 (เช่น A+6+5 = 22 -> 12)
                     # แต่ logic การบวกข้างล่างจัดการเรื่องเปลี่ยน A=11 เป็น 1 แล้ว
                     # ดังนั้น state นี้คือจบแล้วจริงๆ
                     pass
                
                return {current_val: 1.0}

            # Dealer hits: คำนวณความน่าจะเป็นสะสมจากไพ่ใบถัดไป
            outcomes = {}
            for card, prob in self.probs.items():
                if prob == 0: continue
                
                next_val = current_val + card
                next_soft = is_soft

                if card == 11: next_soft = True
                
                # ปรับค่า A ถ้าเกิน 21
                if next_val > 21 and next_soft:
                    next_val -= 10
                    next_soft = False
                
                sub_probs = solve_dealer(next_val, next_soft)
                
                for k, v in sub_probs.items():
                    outcomes[k] = outcomes.get(k, 0) + (v * prob)

            memo[state_key] = outcomes
            return outcomes

        # เริ่มต้น: เจ้ามือมีไพ่ 1 ใบ (upcard)
        start_soft = (upcard_val == 11)
        return solve_dealer(upcard_val, start_soft)

    def solve_hand(self, player_val, is_soft, dealer_probs, can_split=False):
        """
        คำนวณ EV ของผู้เล่น เปรียบเทียบ Hit, Stand, Double, Split
        อิงตาม Section 3.3 และ 3.4
        """
        memo = {}

        def get_stand_ev(p_val):
            # เปรียบเทียบแต้มผู้เล่นกับ Dealer Probabilities
            ev = 0
            for d_res, d_prob in dealer_probs.items():
                if d_res == 'bust':
                    ev += 1.0 * d_prob
                else:
                    d_val = int(d_res)
                    if p_val > d_val: ev += 1.0 * d_prob
                    elif p_val < d_val: ev += -1.0 * d_prob
                    else: ev += 0.0 # Push
            return ev

        def solve_action(curr_val, curr_soft, depth=0):
            # Limit recursion depth just in case, though 21 limit handles it
            if curr_val > 21: return -1.0 # Bust

            # 1. EV of Stand
            ev_stand = get_stand_ev(curr_val)

            # 2. EV of Hit
            ev_hit = 0
            for card, prob in self.probs.items():
                if prob == 0: continue
                next_val = curr_val + card
                next_soft = curr_soft
                if card == 11: next_soft = True
                if next_val > 21 and next_soft:
                    next_val -= 10
                    next_soft = False
                
                # Recursive call
                if next_val > 21:
                    ev_hit += (-1.0 * prob)
                else:
                    # ถ้า Hit แล้วยังไม่ Bust เราจะได้โอกาสตัดสินใจต่อ (Best of Hit/Stand again)
                    # นี่คือ Markov property: state ใหม่ไม่สนใจอดีต
                    # แต่เพื่อความง่ายในการคำนวณแบบแม่นยำ เราจะสมมติว่าถ้า Hit แล้วได้แต้ม X
                    # ค่าของมันคือ Max(Stand@X, Hit@X)
                    # *ต้องระวัง Infinite Loop ถ้าไม่จัดการ state ดีๆ*
                    # ใน BJ แต้มเพิ่มเสมอ ยกเว้น Soft->Hard ดังนั้นจบแน่นอน
                    best_next = solve_action(next_val, next_soft, depth+1)
                    ev_hit += (best_next * prob)

            return max(ev_stand, ev_hit)

        # คำนวณ EV สำหรับแต่ละ Action ที่จุดเริ่มต้น
        
        # 1. Stand
        ev_stand = get_stand_ev(player_val)

        # 2. Hit
        ev_hit = 0
        for card, prob in self.probs.items():
            if prob > 0:
                n_v, n_s = player_val + card, is_soft
                if card == 11: n_s = True
                if n_v > 21 and n_s: n_v -= 10; n_s = False
                
                if n_v > 21: ev_hit += (-1.0 * prob)
                else: ev_hit += (solve_action(n_v, n_s) * prob)

        # 3. Double (Hit 1 ใบ แล้ว Stand เลย)
        ev_double = 0
        for card, prob in self.probs.items():
            if prob > 0:
                n_v, n_s = player_val + card, is_soft
                if card == 11: n_s = True
                if n_v > 21 and n_s: n_v -= 10; n_s = False
                
                if n_v > 21: outcome = -1.0
                else: outcome = get_stand_ev(n_v)
                
                # Double เดิมพัน 2 เท่า ดังนั้น Profit/Loss * 2
                ev_double += (outcome * prob)
        
        # ปรับค่า Double เป็นต่อ 1 หน่วยเดิมพันเพื่อเทียบกับ Hit/Stand 
        # (จริงๆ กำไรคือ 2 เท่า แต่ EV ปกติคิดต่อ unit bet เริ่มต้น)
        # แต่เพื่อการเปรียบเทียบ Decision เราดู Total Profit
        # ถ้า EV Hit = +0.2 (กำไร 0.2), EV Double = +0.3 (กำไร 0.3) -> เลือก Double
        # ดังนั้นใช้ค่าดิบได้เลย
        ev_double_net = ev_double * 2 

        return {
            "stand": ev_stand,
            "hit": ev_hit,
            "double": ev_double_net
        }