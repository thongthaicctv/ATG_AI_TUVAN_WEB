document.addEventListener("DOMContentLoaded", () => {
    document.body.classList.add("app-ready");

    document.querySelectorAll(".js-copy-button").forEach((button) => {
        button.addEventListener("click", async () => {
            const value = button.dataset.copyValue || "";
            if (!value) {
                return;
            }

            try {
                if (navigator.clipboard) {
                    await navigator.clipboard.writeText(value);
                } else {
                    const input = document.createElement("input");
                    input.value = value;
                    document.body.appendChild(input);
                    input.select();
                    document.execCommand("copy");
                    input.remove();
                }
                const originalText = button.textContent;
                button.textContent = "Đã copy";
                window.setTimeout(() => {
                    button.textContent = originalText;
                }, 1400);
            } catch (error) {
                button.textContent = "Không copy được";
            }
        });
    });
});
