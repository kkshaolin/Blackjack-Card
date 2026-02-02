let currentRole = 'player';
let playerHand = { total: 0, isSoft: false, cards: [], cardLabels: [] };
let dealerHand = { upcard: null, cards: [], cardLabels: [] };
let otherCards = [];

// [Fixed] เพิ่มตัวแปรเก็บประวัติการกดเพื่อใช้ตอน Undo ฝั่ง Client
let actionHistory = []; 

function setRole(role) {
    currentRole = role;
    
    document.querySelectorAll('.hand-box').forEach(el => el.classList.remove('role-active'));
    document.querySelectorAll('#role button').forEach(btn => {
        btn.style.backgroundColor = ''; 
        btn.style.color = '';
    });

    const activeBtn = document.querySelector(`#role button[onclick="setRole('${role}')"]`);
    if(activeBtn) {
        activeBtn.style.backgroundColor = '#007bff';
        activeBtn.style.color = 'white';
    }
    
    if(role === 'dealer') document.getElementById('dealer-box').classList.add('role-active');
    else if(role === 'player') document.getElementById('player-box').classList.add('role-active');
    else if(role === 'other') document.getElementById('other-box').classList.add('role-active');
}

function sendCard(value) {
    // 1. อัปเดตข้อมูลฝั่ง Client และ UI
    updateLocalHandState(value);
    
    // [Fixed] บันทึก History ไว้เพื่อ Undo
    actionHistory.push({
        role: currentRole,
        card: value
    });

    // 2. ส่งไปคำนวณที่ Server
    const payload = {
        card: value,
        player_total: playerHand.total,
        is_soft: playerHand.isSoft,
        dealer_upcard: dealerHand.upcard
    };

    fetch('/update_count', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
    })
    .then(response => response.json())
    .then(data => {
        document.getElementById('count-display').innerText = data.new_count;
        updateColor(data.new_count);
        updateEVDisplay(data.ev_results, data.best_move);
    })
    .catch(error => console.error('Error:', error));
}

function undoLastAction() {
    if (actionHistory.length === 0) {
        alert("No actions to undo!");
        return;
    }

    // 1. เรียก API ให้ Server คืนค่า Count
    fetch('/undo', { method: 'POST' })
    .then(response => response.json())
    .then(data => {
        document.getElementById('count-display').innerText = data.new_count;
        updateColor(data.new_count);

        // 2. ลบไพ่ใบสุดท้ายออกจากหน้าจอ (Client UI)
        const lastAction = actionHistory.pop(); // ตอนนี้มีข้อมูลให้ Pop แล้ว
        removeCardFromRole(lastAction.role, lastAction.card);
        
        document.getElementById('ev_list').innerHTML = '<li>Updated (Undo performed)</li>';
    });
}

function removeCardFromRole(role, cardVal) {
    if (role === 'player') {
        playerHand.cards.pop();
        playerHand.cardLabels.pop();
        calculateTotal(playerHand);
    } else if (role === 'dealer') {
        dealerHand.cards.pop();
        dealerHand.cardLabels.pop();
        if (dealerHand.cards.length === 0) dealerHand.upcard = null;
    } else if (role === 'other') {
        otherCards.pop();
    }
    updateUI();
}

function updateLocalHandState(cardVal) {
    let numericVal = 0;
    if (['J', 'Q', 'K', '10'].includes(cardVal)) numericVal = 10;
    else if (cardVal === 'A') numericVal = 11;
    else numericVal = parseInt(cardVal);

    if (currentRole === 'player') {
        playerHand.cards.push(numericVal);
        playerHand.cardLabels.push(cardVal);
        calculateTotal(playerHand);
    } else if (currentRole === 'dealer') {
        if (dealerHand.upcard === null) {
            dealerHand.upcard = (cardVal === 'A') ? 11 : numericVal;
        }
        dealerHand.cards.push(numericVal);
        dealerHand.cardLabels.push(cardVal);
    } else {
        otherCards.push(cardVal);
    }

    updateUI();
}

function calculateTotal(handObj) {
    let sum = 0;
    let aceCount = 0;
    handObj.cards.forEach(val => {
        sum += val;
        if (val === 11) aceCount++;
    });
    while (sum > 21 && aceCount > 0) {
        sum -= 10;
        aceCount--;
    }
    handObj.total = sum;
    handObj.isSoft = (aceCount > 0);
}

function updateUI() {
    document.getElementById('player-cards').innerText = playerHand.cardLabels.join('  ');
    document.getElementById('player-total').innerText = `Total: ${playerHand.total}`;
    
    document.getElementById('dealer-cards').innerText = dealerHand.cardLabels.join('  ');
    let dSum = dealerHand.cards.reduce((a, b) => a + b, 0);
    let dAce = dealerHand.cards.filter(x => x===11).length;
    while(dSum > 21 && dAce > 0) { dSum -= 10; dAce--; }
    document.getElementById('dealer-total').innerText = `Total: ${dSum}`;

    let showOthers = otherCards.slice(-10);
    document.getElementById('other-cards').innerText = showOthers.join('  ');
}

function updateEVDisplay(evResults, bestMove) {
    const list = document.getElementById('ev_list');
    if (!evResults || Object.keys(evResults).length === 0) {
        if(playerHand.cards.length < 2) list.innerHTML = '<li>Waiting for your cards...</li>';
        else if(!dealerHand.upcard) list.innerHTML = '<li>Waiting for dealer upcard...</li>';
        else list.innerHTML = '<li>Calculating...</li>';
        return;
    }

    let html = '';
    for (const [action, ev] of Object.entries(evResults)) {
        const isBest = (action === bestMove);
        const style = isBest ? 'style="font-weight:bold; color:var(--accent-color); font-size: 1.1em;"' : '';
        const icon = isBest ? '✅' : '';
        html += `<li ${style}>${action.toUpperCase()}: ${ev.toFixed(4)} ${icon}</li>`;
    }
    list.innerHTML = html;
}

function resetCounter() {
    if(!confirm("Start New Shoe (Reset Count to 0)?")) return;
    fetch('/reset', { method: 'POST' })
    .then(response => response.json())
    .then(data => {
        document.getElementById('count-display').innerText = data.new_count;
        updateColor(data.new_count);
        resetGameRound();
        otherCards = [];
        updateUI();
    });
}

function resetGameRound() {
    playerHand = { total: 0, isSoft: false, cards: [], cardLabels: [] };
    dealerHand = { upcard: null, cards: [], cardLabels: [] };
    
    currentRole = 'player'; 
    setRole('player');
    
    document.getElementById('ev_list').innerHTML = '<li>New Round Started</li>';
    updateUI();
}

function updateColor(val) {
    const display = document.getElementById('count-display');
    if (val > 0) { display.style.color = '#4CAF50'; display.innerText = "+" + val; }
    else if (val < 0) { display.style.color = '#d32f2f'; }
    else { display.style.color = '#f0f0f0'; }
}

document.addEventListener("DOMContentLoaded", () => {
    setRole('player');
    updateUI();
});