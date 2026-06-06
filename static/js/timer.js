let totalQuestions = document.getElementById("totalQuestions").value;

// 👉 45 sec per question
let timeLeft = totalQuestions * 45;

let timer = setInterval(function () {

    let minutes = Math.floor(timeLeft / 60);
    let seconds = timeLeft % 60;

    document.getElementById("timer").innerHTML =
        minutes + ":" + (seconds < 10 ? "0" : "") + seconds;

    timeLeft--;

    if (timeLeft < 0) {
        clearInterval(timer);
        alert("Time's up! Submitting exam...");
        document.getElementById("examForm").submit();
    }

}, 1000);