document.addEventListener("DOMContentLoaded", function () {
    var colorButtons = document.querySelectorAll(".color-circle");
    var hiddenInput = document.querySelector('input[name="color"]');
    var logoutToggle = document.querySelector("[data-logout-toggle]");
    var logoutConfirm = document.querySelector("[data-logout-confirm]");
    var countdownNodes = document.querySelectorAll("[data-countdown]");

    function formatCountdown(secondsLeft) {
        if (secondsLeft <= 0) {
            return "Время вышло";
        }

        var days = Math.floor(secondsLeft / 86400);
        var hours = Math.floor((secondsLeft % 86400) / 3600);
        var minutes = Math.floor((secondsLeft % 3600) / 60);

        if (days > 0) {
            return days + " д. " + hours + " ч.";
        }
        if (hours > 0) {
            return hours + " ч. " + minutes + " мин.";
        }
        return Math.max(1, minutes) + " мин.";
    }

    function updateCountdowns() {
        var now = Math.floor(Date.now() / 1000);
        countdownNodes.forEach(function (node) {
            var deadline = Number(node.getAttribute("data-countdown"));
            if (!deadline) {
                return;
            }
            node.textContent = formatCountdown(deadline - now);
        });
    }

    colorButtons.forEach(function (button) {
        button.addEventListener("click", function () {
            colorButtons.forEach(function (item) {
                item.classList.remove("color-selected");
            });
            button.classList.add("color-selected");
            if (hiddenInput) {
                hiddenInput.value = button.getAttribute("data-color");
            }
        });
    });

    if (logoutToggle && logoutConfirm) {
        logoutToggle.addEventListener("click", function () {
            var isHidden = logoutConfirm.hasAttribute("hidden");
            if (isHidden) {
                logoutConfirm.removeAttribute("hidden");
            } else {
                logoutConfirm.setAttribute("hidden", "");
            }
        });
    }

    if (countdownNodes.length) {
        updateCountdowns();
        setInterval(updateCountdowns, 60000);
    }
});
