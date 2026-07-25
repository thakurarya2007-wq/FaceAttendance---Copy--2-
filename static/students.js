let students = [];

// =====================================
// Load Students
// =====================================

async function loadStudents() {

    try {

        const response = await fetch("/students_data");

        students = await response.json();

        displayStudents(students);

    } catch (error) {

        console.error(error);

    }

}

// =====================================
// Display Students
// =====================================

function displayStudents(list) {

    const container = document.getElementById("studentsContainer");

    container.innerHTML = "";

    if (list.length === 0) {

        container.innerHTML = "<h2>No Students Found</h2>";

        return;

    }

    list.forEach(student => {

        container.innerHTML += `

        <div class="student-card">

            <img
                src="${student.photo}"
                class="student-photo"
                onerror="this.src='https://ui-avatars.com/api/?name=Student&background=2563eb&color=ffffff&size=200'">

            <h2>${student.name}</h2>

            <p><strong>Roll Number</strong></p>
            <p>${student.roll}</p>

            <p><strong>Captured Images</strong></p>
            <p>${student.images}</p>

            <input
                type="file"
                id="file-${student.roll}"
                accept="image/*"
                style="display:none"
                onchange="changePhoto('${student.roll}', this)">

            <button
                class="view-btn"
                onclick="viewStudent('${student.roll}')">

                👁 View Profile

            </button>

            <button
                class="edit-btn"
                onclick="openEditModal('${student.name}','${student.roll}')">

                ✏ Edit Details

            </button>

            <button
                class="view-btn"
                onclick="document.getElementById('file-${student.roll}').click()">

                📷 Change Picture

            </button>

            <button
                class="delete-btn"
                onclick="deleteStudent('${student.roll}')">

                🗑 Delete Student

            </button>

        </div>

        `;

    });

}

// =====================================
// View Profile
// =====================================

function viewStudent(roll) {

    window.location.href = "/profile/" + roll;

}

// =====================================
// Edit Student
// =====================================

function openEditModal(name, roll) {

    document.getElementById("editModal").style.display = "flex";

    document.getElementById("editName").value = name;

    document.getElementById("editRoll").value = roll;

    document.getElementById("oldRoll").value = roll;

}

function closeEditModal() {

    document.getElementById("editModal").style.display = "none";

}

async function saveStudent() {

    const name = document.getElementById("editName").value.trim();

    const roll = document.getElementById("editRoll").value.trim();

    const old_roll = document.getElementById("oldRoll").value;

    if (name === "" || roll === "") {

        alert("Please fill all fields.");

        return;

    }

    const response = await fetch("/edit_student", {

        method: "POST",

        headers: {

            "Content-Type": "application/json"

        },

        body: JSON.stringify({

            old_roll: old_roll,

            name: name,

            roll: roll

        })

    });

    const result = await response.json();

    alert(result.message);

    if (result.success) {

        closeEditModal();

        loadStudents();

    }

}

// =====================================
// Upload Profile Picture
// =====================================

async function changePhoto(roll, input) {

    if (input.files.length === 0)
        return;

    let formData = new FormData();

    formData.append("roll", roll);

    formData.append("photo", input.files[0]);

    const response = await fetch("/upload_profile", {

        method: "POST",

        body: formData

    });

    const result = await response.json();

    alert(result.message);

    loadStudents();

}

// =====================================
// Delete Student
// =====================================

async function deleteStudent(roll) {

    if (!confirm("Delete this student?"))
        return;

    const response = await fetch("/delete_student/" + roll, {

        method: "DELETE"

    });

    const result = await response.json();

    alert(result.message);

    loadStudents();

}

// =====================================
// Search
// =====================================

function searchStudents() {

    const text = document
        .getElementById("search")
        .value
        .toLowerCase();

    const filtered = students.filter(student =>

        student.name.toLowerCase().includes(text) ||

        student.roll.toLowerCase().includes(text)

    );

    displayStudents(filtered);

}

// =====================================
// Close Modal
// =====================================

window.onclick = function(event) {

    const modal = document.getElementById("editModal");

    if (event.target === modal) {

        closeEditModal();

    }

};

// =====================================
// Load
// =====================================

loadStudents();