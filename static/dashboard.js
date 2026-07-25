// ===============================
// Dashboard JavaScript
// ===============================

function updateClock() {

    const now = new Date();

    document.getElementById("clock").textContent =
        now.toLocaleString();

    document.getElementById("today").textContent =
        now.toLocaleDateString();
}

// Update immediately
updateClock();

// Update every second
setInterval(updateClock, 1000);


// ===============================
// Load Dashboard Statistics
// ===============================

async function loadDashboardStats() {

    try {

        const response = await fetch("/dashboard_stats");

        const data = await response.json();

        document.getElementById("students").textContent =
            data.students;

        document.getElementById("present").textContent =
            data.present;

        if (data.today) {

            document.getElementById("today").textContent =
                data.today;
        }

    } catch (error) {

        console.error("Dashboard Error:", error);

        document.getElementById("students").textContent = "--";
        document.getElementById("present").textContent = "--";

    }

}

// Load when page opens
loadDashboardStats();

// Refresh every 10 seconds
setInterval(loadDashboardStats, 10000);