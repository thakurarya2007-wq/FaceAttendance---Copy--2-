const tbody =
document.querySelector("tbody");

const search =
document.getElementById("search");

let records=[];

fetch("/attendance_data")

.then(res=>res.json())

.then(data=>{

records=data;

showData(records);

});

function showData(data){

tbody.innerHTML="";

data.forEach(student=>{

tbody.innerHTML+=`

<tr>

<td>${student.Name}</td>

<td>${student["Roll Number"]}</td>

<td>${student.Date}</td>

<td>${student.Time}</td>

</tr>

`;

});

}

search.addEventListener("keyup",()=>{

const text=
search.value.toLowerCase();

const filtered=
records.filter(student=>

student.Name.toLowerCase().includes(text)

||

student["Roll Number"].toLowerCase().includes(text)

);

showData(filtered);

});