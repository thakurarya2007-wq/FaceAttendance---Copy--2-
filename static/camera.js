const video = document.getElementById("video");
const canvas = document.getElementById("canvas");

const nameInput = document.getElementById("name");
const rollInput = document.getElementById("roll");

const captureBtn = document.getElementById("captureBtn");

const progressFill = document.getElementById("progressFill");
const progressText = document.getElementById("progressText");

const result = document.getElementById("result");

// ===============================
// Start Camera
// ===============================

navigator.mediaDevices.getUserMedia({
    video: {
        facingMode: "user"
    },
    audio: false
})
.then(stream => {
    video.srcObject = stream;
})
.catch(() => {
    showMessage("❌ Camera Permission Denied", false);
});

// ===============================
// Helper
// ===============================

function showMessage(message, success = true) {

    result.innerHTML = message;

    result.className = "";

    if(success){

        result.classList.add("success");

    }else{

        result.classList.add("error");

    }

}

// ===============================
// Capture Face
// ===============================

captureBtn.addEventListener("click", () => {

    const name = nameInput.value.trim();

    const roll = rollInput.value.trim();

    if(name === "" || roll === ""){

        showMessage("Enter Name and Roll Number", false);

        return;

    }

    captureBtn.disabled = true;

    captureBtn.innerHTML = "Uploading...";

    canvas.width = video.videoWidth;

    canvas.height = video.videoHeight;

    canvas.getContext("2d").drawImage(
        video,
        0,
        0
    );

    const image = canvas.toDataURL("image/jpeg");

    fetch("/save_face",{

        method:"POST",

        headers:{
            "Content-Type":"application/json"
        },

        body:JSON.stringify({

            name:name,

            roll:roll,

            image:image

        })

    })

    .then(res=>res.json())

    .then(data=>{

        captureBtn.disabled = false;

        captureBtn.innerHTML = "📷 Capture Face";

        let percent = (data.count/30)*100;

        progressFill.style.width = percent + "%";

        progressText.innerHTML =
        `${data.count} / 30 Images`;

        if(data.message.includes("Saved")){

            showMessage("✅ " + data.message,true);

        }

        else if(data.message.includes("Completed")){

            progressFill.style.width="100%";

            progressText.innerHTML="30 / 30 Images";

            showMessage("🎉 Registration Completed Successfully",true);

            captureBtn.disabled=true;

            captureBtn.innerHTML="Completed";

        }

        else{

            showMessage(data.message,false);

        }

    })

    .catch(()=>{

        captureBtn.disabled=false;

        captureBtn.innerHTML="📷 Capture Face";

        showMessage("Server Error",false);

    });

});