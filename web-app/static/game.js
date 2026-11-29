const canvas = document.getElementById("gameCanvas");
const ctx = canvas.getContext("2d");
const scoreVal = document.getElementById("scoreVal");
const statusText = document.getElementById("statusText");
const timerVal = document.getElementById("timerVal");

let score = 0;
let fruits = [];
let bladeTrail = [];
let isSlicing = false;
let isGameOver = false;
let timeLeft = 60;

const fruitEmojis = ["🍎", "🍏", "🍋", "🍊", "🍑", "🍇", "🍐", "🍈"]

function resizeCanvas() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
}

const gameTimer = setInterval(() => {
    if (isGameOver) return;
    timeLeft--;
    timerVal.innerText = timeLeft;
    if (timeLeft <= 0) {
        endGame();
    }

}, 1000);

async function endGame() {
    isGameOver = true;
    clearInterval(gameTimer);

    if(GAME_MODE === "gesture"){
        const video = document.getElementById("webcam");
        if(video.srcObject){
            video.srcObject.getTracks().forEach(track => track.stop());
        }
    }

    document.getElementById("finalScore").innerText = score;
    document.getElementById("gameOverScreen").style.display = "flex";

    try {
        await fetch('/api/scores',{
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({score: score, mode: GAME_MODE})
        });
    } catch (error){
        console.log("could not save score to database")
    }
    await loadLeaderboard();
}

async function loadLeaderboard() {
    try{
        const res = await fetch('/api/leaderboard');
        const { scores } = await res.json();
        const list = document.getElementById('leaderboard');
        list.innerHTML = scores.map((s, i) => `<li>${i+1}. <b>${s.score}</b> - ${s.mode}</li>`).join('');
    } catch (e) {
        console.log('could not load leaderboard', e);
    }
}

window.addEventListener("resize", resizeCanvas);
resizeCanvas();

//changing controls based on game mode gesture or manual(used to test the game before add gesture)

if(GAME_MODE === "manual"){
    canvas.addEventListener("mousedown", () => { if(!isGameOver) isSlicing = true;});
    canvas.addEventListener("mouseup", () => isSlicing = false);
    canvas.addEventListener("mouseleave", () => isSlicing = false);
    canvas.addEventListener("mousemove", (e) => {
        if (isSlicing) {
            bladeTrail.push({x: e.clientX, y: e.clientY});
        }
    });
}
//gesture control
else if (GAME_MODE === "gesture") {
    const video = document.getElementById("webcam");
    const hiddenCanvas = document.getElementById("hiddenCanvas");
    const hiddenCtx = hiddenCanvas.getContext("2d");

    hiddenCanvas.width = 320;
    hiddenCanvas.height = 240;

    async function startCamera() {
        try{
            const stream = await navigator.mediaDevices.getUserMedia({ video: true});
        
        video.srcObject = stream;
        statusText.innerText = "slice using your index finger"
        setInterval(sendFrameToML, 100);
        }catch (err) {
            statusText.innerText = "camera unaccessable";
        }
    }

    let frameId = 0;
    const sessionId = "session_" + Date.now();
    let isSendingFrame = false;

    async function sendFrameToML() {
        if (isGameOver) return;
        if (video.readyState !== video.HAVE_ENOUGH_DATA){
            return;
        }
        if (isSendingFrame){
            return;
        }

        isSendingFrame = true;

        hiddenCtx.drawImage(video, 0, 0, hiddenCanvas.width, hiddenCanvas.height);
        
        hiddenCanvas.toBlob(async (blob) => {
            if (!blob){
                isSendingFrame=false;
                return;
            }

            const formData = new FormData();
            formData.append("frame", blob, "frame.jpg");
            formData.append("frame_id", frameId++);
            formData.append("session_id", sessionId);

            try{
                const response = await fetch('/api/track',{
                    method: 'POST',
                    body: formData
                });
                const data = await response.json();

                if (data.found){
                    isSlicing=true;
                    statusText.innerText=`Tracking! (${data.inference_ms}ms)`;

                    bladeTrail.push({
                        x: data.x * canvas.width,
                        y: data.y * canvas.height
                    });
                }
                else{
                    isSlicing=false;
                    statusText.innerText = "show your hand";
                }
            } catch(error){
                console.log("ml tracker is offline");
            }finally{
                isSendingFrame = false;
            }
        }, "image/jpeg", 0.5);
    }
    startCamera();
}



class Fruit {
    constructor() {
        this.x = Math.random() * (canvas.width - 100) + 50;
        this.y = canvas.height + 50;

        this.vx = (Math.random() - 0.5) * 8;

        const jumpHeight = canvas.height * 0.7;
        this.gravity = 0.15;
        this.vy = -Math.sqrt(2 * this.gravity * jumpHeight);

        this.radius = 40;
        this.emoji = fruitEmojis[Math.floor(Math.random() * fruitEmojis.length)];
    }

    update() {
        this.x += this.vx;
        this.y += this.vy;
        this.vy += this.gravity;

        if(this.x - this.radius < 0){
            this.x = this.radius;
            this.vx = Math.abs(this.vx);
        }
        else if(this.x + this.radius > canvas.width){
            this.x = canvas.width - this.radius;
            this.vx = -Math.abs(this.vx)
        }
    }

    draw() {
        ctx.font = `${this.radius * 2}px Arial`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(this.emoji, this.x, this.y);
    }
}

setInterval(() => {
    if (!isGameOver) fruits.push(new Fruit());
}, 800);

function gameLoop(){
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    for (let i = fruits.length - 1; i>= 0; i--){
        let f = fruits[i];
        f.update();
        f.draw();

        if (f.y > canvas.height + 100){
            fruits.splice(i, 1);
            continue;
        }

        if (isSlicing && bladeTrail.length>0){
            let currentBladePos = bladeTrail[bladeTrail.length-1];
            let distance = Math.hypot(f.x-currentBladePos.x, f.y - currentBladePos.y);
            
            if (distance < f.radius + 20) {
                fruits.splice(i, 1);
                score+=10;
                scoreVal.innerText = score;
            }
        }
    }

    if(bladeTrail.length > 0) {
        for(let i = 1; i < bladeTrail.length; i++){
            const p1 = bladeTrail[i-1];
            const p2 = bladeTrail[i];

            const alpha = i/bladeTrail.length;
            const width = 2 + (alpha * 10);

            ctx.beginPath();
            ctx.moveTo(p1.x, p1.y);
            ctx.lineTo(p2.x, p2.y);

            ctx.strokeStyle = GAME_MODE === "gesture"
                ? `rgba(0, 255, 204, ${alpha})`
                : `rgba(0, 123, 255, ${alpha})`;

            ctx.lineWidth = width;
            ctx.lineCap = "round";
            ctx.lineJoin = "round";
            ctx.stroke();
        }

        if(bladeTrail.length > 1) {
            const head = bladeTrail[bladeTrail.length-1];
            ctx.beginPath();
            ctx.arc(head.x, head.y, 6, 0, Math.PI*2);
            ctx.fileStyle = GAME_MODE === "gesture" ? "rgba(0, 255, 204, 1)" : "rgba(0, 123, 255, 1)";
            ctx.fill();
        }

    }

    if (bladeTrail.length > 15){
        bladeTrail.shift();
    }
    else if (!isSlicing) {
        bladeTrail = [];
    }
    requestAnimationFrame(gameLoop);
}

gameLoop()