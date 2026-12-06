(() => {
    function playScan(attempt = 0) {
        const scan = document.querySelector(".term .scan");

        if (!scan) {
            if (attempt < 30) {
                requestAnimationFrame(() => playScan(attempt + 1));
            }
            return;
        }

        if (scan.dataset.played === "true") {
            return;
        }

        scan.dataset.played = "true";
        scan.style.animation = "none";
        scan.style.opacity = "0";

        if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
            return;
        }

        scan.animate(
            [
                { top: "-46px", opacity: 0 },
                { top: "0%", opacity: 0.8, offset: 0.15 },
                { top: "85%", opacity: 0.8, offset: 0.85 },
                { top: "100%", opacity: 0 }
            ],
            { duration: 1100, easing: "ease-out", iterations: 1 }
        );
    }

    playScan();
})();
(() => {
    if (document.documentElement.dataset.scamtraceLinkNote === "true") {
        return;
    }

    document.documentElement.dataset.scamtraceLinkNote = "true";

    document.addEventListener("click", (event) => {
        const trigger = event.target.closest(".demo-link-trigger");
        if (!trigger) return;

        const note = document.getElementById(trigger.getAttribute("aria-controls"));
        if (!note) return;

        const isOpening = note.hidden;
        note.hidden = !isOpening;
        trigger.setAttribute("aria-expanded", String(isOpening));
    });
})();
(() => {
    function mountCircuit() {
        const hero = document.querySelector(".hero");
        const container = hero?.closest(".block-container");

        if (!container) return false;
        if (container.querySelector(".scamtrace-circuit")) return true;

        const canvas = document.createElement("canvas");
        canvas.className = "scamtrace-circuit";
        canvas.setAttribute("aria-hidden", "true");
        container.prepend(canvas);

        const ctx = canvas.getContext("2d");
        if (!ctx) {
            canvas.remove();
            return true;
        }

        // Coordinates are percentages of the canvas width and height.
        const traces = [
            [[8, 76], [16, 76], [25, 64], [25, 24], [37, 8], [65, 8], [72, 1], [98, 1]],
            [[4, 84], [18, 84], [30, 68], [30, 27], [40, 14], [70, 14], [81, 3], [99, 3]],
            [[13, 92], [24, 92], [35, 78], [35, 30], [44, 20], [74, 20], [86, 8], [99, 8]],
            [[30, 97], [50, 97], [61, 87], [79, 87], [93, 72], [93, 45], [99, 37]],
            [[41, 92], [54, 92], [64, 82], [83, 82], [97, 68], [97, 50], [100, 47]],
            [[52, 99], [67, 99], [76, 91], [88, 91], [100, 78]],
        ];

        function draw() {
            const { width, height } = canvas.getBoundingClientRect();
            if (!width || !height) return;

            const scale = Math.min(window.devicePixelRatio || 1, 2);
            canvas.width = Math.round(width * scale);
            canvas.height = Math.round(height * scale);
            ctx.setTransform(scale, 0, 0, scale, 0, 0);

            ctx.lineWidth = 1.2;
            ctx.lineJoin = "round";
            ctx.lineCap = "round";

            traces.forEach((points, index) => {
                const color = index % 2 === 0 ? "#38dff5" : "#7180ff";
                ctx.strokeStyle = color;
                ctx.shadowColor = color;
                ctx.shadowBlur = 10;
                ctx.globalAlpha = index % 2 === 0 ? 0.65 : 0.46;

                ctx.beginPath();
                points.forEach(([x, y], pointIndex) => {
                    const px = width * x / 100;
                    const py = height * y / 100;

                    if (pointIndex === 0) {
                        ctx.moveTo(px, py);
                    } else {
                        ctx.lineTo(px, py);
                    }
                });
                ctx.stroke();

                const [x, y] = points[0];
                ctx.fillStyle = color;
                ctx.globalAlpha = 0.95;
                ctx.beginPath();
                ctx.arc(width * x / 100, height * y / 100, 2.7, 0, Math.PI * 2);
                ctx.fill();
            });
        }

        const resizeObserver = new ResizeObserver(draw);
        resizeObserver.observe(canvas);
        draw();
        return true;
    }

    if (!mountCircuit()) {
        const observer = new MutationObserver(() => {
            if (mountCircuit()) observer.disconnect();
        });
        observer.observe(document.body, { childList: true, subtree: true });
        setTimeout(() => observer.disconnect(), 5000);
    }
})();