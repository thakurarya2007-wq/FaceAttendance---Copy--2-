async function loadReport() {

    const stats = await fetch("/dashboard_analytics");
    const data = await stats.json();

    document.getElementById("students").innerHTML = data.students;
    document.getElementById("present").innerHTML = data.present;
    document.getElementById("absent").innerHTML = data.absent;
    document.getElementById("percentage").innerHTML = data.percentage + "%";

    const attendance = await fetch("/attendance_data");
    const rows = await attendance.json();

    let html = "";

    rows.forEach(r => {

        html += `
        <tr>
            <td>${r.roll}</td>
            <td>${r.name}</td>
            <td>${r.date}</td>
            <td>${r.time}</td>
            <td>${r.status}</td>
        </tr>
        `;

    });

    document.getElementById("reportTable").innerHTML = html;

}

loadReport();