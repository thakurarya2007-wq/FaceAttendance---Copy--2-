const video = document.getElementById("video");
const canvas = document.getElementById("canvas");

const startBtn = document.getElementById("startBtn");
const stopBtn = document.getElementById("stopBtn");

const studentName = document.getElementById("studentName");
const studentRoll = document.getElementById("studentRoll");
const confidence = document.getElementById("confidence");
const statusText = document.getElementById("status");

let stream = null;
let interval = null;

// ==========================
// Start Camera
// ==========================

async function startCamera() {

    try {

        stream = await navigator.mediaDevices.getUserMedia({
            video: {
                facingMode: "user"
            },
            audio: false
        });

        video.srcObject = stream;

    }

    catch (err) {

        alert("Unable to access camera.");

    }

}

// ==========================
// Stop Camera
// ==========================

function stopCamera() {

    if (stream) {

        stream.getTracks().forEach(track => track.stop());

    }

    clearInterval(interval);

}

// ==========================
// Recognition
// ==========================

function recognizeFace() {

    canvas.width = video.videoWidth;

    canvas.height = video.videoHeight;

    canvas.getContext("2d").drawImage(
        video,
        0,
        0
    );

    const image = canvas.toDataURL("image/jpeg");

    fetch("/recognize", {

        method: "POST",

        headers: {

            "Content-Type": "application/json"

        },

        body: JSON.stringify({

            image: image

        })

    })

    .then(response => response.json())

    .then(data => {

        if (data.name) {

            studentName.innerHTML = "👤 " + data.name;

            studentRoll.innerHTML = data.roll;

            confidence.innerHTML = data.confidence + "%";

            statusText.innerHTML = "✅ " + data.message;

            statusText.style.color = "#22c55e";

            studentName.style.color = "#4ade80";

        }

        else {

            studentName.innerHTML = "Searching...";

            studentRoll.innerHTML = "--";

            confidence.innerHTML = "--";

            statusText.innerHTML = "🔍 " + data.message;

            statusText.style.color = "#facc15";

            studentName.style.color = "#ffffff";

        }

    })

    .catch(() => {

        statusText.innerHTML = "❌ Server Error";

        statusText.style.color = "#ef4444";

    });

}

// ==========================
// Buttons
// ==========================

startBtn.addEventListener("click", async () => {

    await startCamera();

    statusText.innerHTML = "Scanning...";

    statusText.style.color = "#38bdf8";

    interval = setInterval(recognizeFace, 1000);

});

stopBtn.addEventListener("click", () => {

    stopCamera();

    statusText.innerHTML = "Stopped";

    statusText.style.color = "#ef4444";

});