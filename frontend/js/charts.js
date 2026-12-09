window.AppCharts = (() => {
  const instances = {};

  const PALETTE = [
    "#20CFAF",
    "#39C779",
    "#38BDF8",
    "#F59E0B",
    "#EF4444",
    "#A3E635",
    "#94A3B8",
    "#14B8A6",
  ];

  function destroyChart(id) {
    if (instances[id]) {
      instances[id].destroy();
      delete instances[id];
    }
  }

  function drawFallbackCanvas(canvasId, labels, values, type) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const rect = canvas.parentElement.getBoundingClientRect();
    canvas.width = Math.max(320, rect.width || 420);
    canvas.height = Math.max(220, rect.height || 260);
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (!values.length) return;
    const pad = 34;
    const w = canvas.width - pad * 2;
    const h = canvas.height - pad * 2;
    const maxV = Math.max(...values, 1);

    ctx.strokeStyle = "rgba(255,255,255,0.12)";
    ctx.beginPath();
    ctx.moveTo(pad, pad);
    ctx.lineTo(pad, canvas.height - pad);
    ctx.lineTo(canvas.width - pad, canvas.height - pad);
    ctx.stroke();

    if (type === "bar" || type === "doughnut") {
      const bw = Math.max(10, w / values.length - 8);
      values.forEach((v, i) => {
        const bh = (v / maxV) * h;
        const x = pad + i * (w / values.length) + 4;
        const y = canvas.height - pad - bh;
        ctx.fillStyle = PALETTE[i % PALETTE.length];
        ctx.fillRect(x, y, bw, bh);
      });
    } else {
      ctx.strokeStyle = "#20CFAF";
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      values.forEach((v, i) => {
        const x = pad + (i / Math.max(1, values.length - 1)) * w;
        const y = canvas.height - pad - (v / maxV) * h;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();
    }
  }

  function renderLineChart(canvasId, labels, datasets) {
    destroyChart(canvasId);
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    if (typeof window.Chart === "undefined") {
      drawFallbackCanvas(canvasId, labels, datasets[0]?.data || [], "line");
      return;
    }

    instances[canvasId] = new window.Chart(canvas, {
      type: "line",
      data: {
        labels,
        datasets: datasets.map((ds, idx) => ({
          tension: 0.3,
          borderWidth: 2.5,
          pointRadius: labels.length > 30 ? 1.5 : 3.5,
          pointHoverRadius: 6,
          borderColor: ds.color || PALETTE[idx % PALETTE.length],
          backgroundColor: ds.fillColor || "rgba(32, 207, 175, 0.14)",
          fill: ds.fill !== undefined ? ds.fill : true,
          ...ds,
        })),
      },
      options: baseOptions(),
    });
  }

  function renderBarChart(canvasId, labels, datasets, horizontal = false) {
    destroyChart(canvasId);
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    if (typeof window.Chart === "undefined") {
      drawFallbackCanvas(canvasId, labels, datasets[0]?.data || [], "bar");
      return;
    }

    instances[canvasId] = new window.Chart(canvas, {
      type: "bar",
      data: {
        labels,
        datasets: datasets.map((ds, idx) => ({
          borderRadius: 6,
          backgroundColor: ds.backgroundColor || PALETTE[idx % PALETTE.length],
          borderColor: "transparent",
          ...ds,
        })),
      },
      options: {
        ...baseOptions(),
        indexAxis: horizontal ? "y" : "x",
      },
    });
  }

  function renderDoughnutChart(canvasId, labels, data) {
    destroyChart(canvasId);
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    if (typeof window.Chart === "undefined") {
      drawFallbackCanvas(canvasId, labels, data, "doughnut");
      return;
    }

    instances[canvasId] = new window.Chart(canvas, {
      type: "doughnut",
      data: {
        labels,
        datasets: [
          {
            data,
            backgroundColor: PALETTE,
            borderColor: "#303030",
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "62%",
        plugins: {
          legend: {
            position: "right",
            labels: {
              color: "#F5F5F5",
              boxWidth: 12,
              padding: 12,
              font: { size: 11.5 },
            },
          },
        },
      },
    });
  }

  function baseOptions() {
    return {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          labels: { color: "#F5F5F5", font: { size: 12 } },
        },
        tooltip: {
          backgroundColor: "#202020",
          borderColor: "#4A4A4A",
          borderWidth: 1,
          titleColor: "#F5F5F5",
          bodyColor: "#C8C8C8",
        },
      },
      scales: {
        x: {
          ticks: { color: "#A0A0A0", maxRotation: 35 },
          grid: { color: "rgba(255, 255, 255, 0.05)" },
        },
        y: {
          ticks: { color: "#A0A0A0" },
          grid: { color: "rgba(255, 255, 255, 0.07)" },
        },
      },
    };
  }

  return {
    renderLineChart,
    renderBarChart,
    renderDoughnutChart,
  };
})();
