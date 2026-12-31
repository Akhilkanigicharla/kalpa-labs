// Ships drawn from the side, always upright: seen from straight above, a ship is only a stack of sails. Size is the hull length in pixels.
export const FLAT = Object.freeze({ ship: true, liner: true });
export function drawFlat(x, { id, px, py, size, left, time = 0, o = 1 }) {
  const P = (pts, fill) => {
    x.beginPath();
    pts.forEach((q, i) =>
      i === 0 ? x.moveTo(q[0], q[1]) : q.length === 4 ? x.quadraticCurveTo(q[0], q[1], q[2], q[3]) : x.lineTo(q[0], q[1]),
    );
    x.closePath();
    if (fill) {
      x.fillStyle = fill;
      x.fill();
    }
  };
  const L = (a, b, c, d, w, col) => {
    x.beginPath();
    x.moveTo(a, b);
    x.lineTo(c, d);
    x.lineWidth = w;
    x.strokeStyle = col;
    x.stroke();
  };
  x.save();
  x.globalAlpha *= o;
  x.translate(px, py);
  x.scale(left ? -size : size, size);
  x.rotate(Math.sin(time * 3.1) * 0.035);
  x.translate(0, Math.sin(time * 4.3) * 0.012 - 0.12);
  x.lineCap = "round";
  x.lineJoin = "round";
  x.shadowColor = "rgba(0,0,0,.45)";
  x.shadowBlur = size * 0.05;
  x.shadowOffsetY = size * 0.015;
  if (id === "ship") {
    const wood = "#7a4322",
      dark = "#4a2712",
      sail = "#fff6df",
      fold = "#e7d6b0";
    L(0.38, -0.02, 0.64, -0.2, 0.018, dark);
    for (const [m, h] of [
      [-0.29, 0.5],
      [0, 0.66],
      [0.25, 0.5],
    ])
      L(m, 0, m, -h, 0.018, dark);
    P(
      [
        [0.3, -0.44],
        [0.63, -0.19],
        [0.44, -0.16, 0.32, -0.12],
      ],
      sail,
    );
    for (const [m, w, y, h] of [
      [-0.29, 0.2, -0.27, 0.2],
      [-0.29, 0.14, -0.46, 0.15],
      [0, 0.27, -0.31, 0.25],
      [0, 0.19, -0.6, 0.24],
      [0.25, 0.2, -0.27, 0.2],
      [0.25, 0.14, -0.46, 0.15],
    ]) {
      P(
        [
          [m - w / 2, y],
          [m + w / 2, y],
          [m + w / 2 + 0.07, y + h * 0.5, m + w / 2, y + h],
          [m - w / 2, y + h],
          [m - w / 2 + 0.07, y + h * 0.5, m - w / 2, y],
        ],
        sail,
      );
      x.shadowColor = "transparent";
      P(
        [
          [m - w / 2, y + h * 0.78],
          [m + w / 2 + 0.03, y + h * 0.78],
          [m + w / 2, y + h],
          [m - w / 2, y + h],
        ],
        fold,
      );
    }
    P(
      [
        [0, -0.66],
        [-0.14, -0.63],
        [0, -0.6],
      ],
      "#d3342b",
    );
    P(
      [
        [-0.5, -0.15],
        [-0.3, -0.13],
        [-0.27, -0.02],
        [0.28, -0.02],
        [0.34, -0.08],
        [0.5, -0.1],
        [0.44, 0.16, 0.24, 0.19],
        [-0.32, 0.19],
        [-0.47, 0.14, -0.5, -0.15],
      ],
      wood,
    );
    P(
      [
        [-0.47, 0.03],
        [0.42, 0.03],
        [0.38, 0.07],
        [-0.45, 0.07],
      ],
      "#e8b65a",
    );
    for (let i = 0; i < 6; i++)
      P(
        [
          [-0.36 + i * 0.12, 0.095],
          [-0.32 + i * 0.12, 0.095],
          [-0.32 + i * 0.12, 0.13],
          [-0.36 + i * 0.12, 0.13],
        ],
        dark,
      );
  } else {
    for (let i = 0; i < 4; i++) {
      const q = (time * 0.6 + i / 4) % 1;
      x.beginPath();
      x.ellipse(-0.05 - q * 0.42, -0.42 - q * 0.13, 0.035 + q * 0.07, 0.03 + q * 0.05, 0, 0, 7);
      x.fillStyle = `rgba(235,238,242,${0.75 * (1 - q)})`;
      x.shadowColor = "transparent";
      x.fill();
    }
    L(0.32, 0, 0.32, -0.42, 0.014, "#8a5a34");
    L(-0.36, 0, -0.36, -0.42, 0.014, "#8a5a34");
    L(0.32, -0.4, 0.5, -0.03, 0.006, "#dfe5ec");
    L(-0.36, -0.4, -0.5, -0.03, 0.006, "#dfe5ec");
    L(0.32, -0.4, -0.36, -0.4, 0.006, "#dfe5ec");
    P(
      [
        [-0.11, -0.12],
        [-0.1, -0.38],
        [0.02, -0.38],
        [0.03, -0.12],
      ],
      "#c8372c",
    );
    P(
      [
        [-0.103, -0.32],
        [-0.1, -0.4],
        [0.02, -0.4],
        [0.023, -0.32],
      ],
      "#16191e",
    );
    P(
      [
        [-0.29, -0.13],
        [0.22, -0.13],
        [0.24, 0],
        [-0.31, 0],
      ],
      "#fbf7ec",
    );
    for (let i = 0; i < 8; i++)
      P(
        [
          [-0.26 + i * 0.06, -0.09],
          [-0.23 + i * 0.06, -0.09],
          [-0.23 + i * 0.06, -0.05],
          [-0.26 + i * 0.06, -0.05],
        ],
        "#2c4a66",
      );
    P(
      [
        [-0.52, -0.04],
        [0.54, -0.05],
        [0.48, 0.12, 0.42, 0.15],
        [-0.42, 0.15],
        [-0.5, 0.1, -0.52, -0.04],
      ],
      "#1d2229",
    );
    P(
      [
        [-0.5, 0.075],
        [0.485, 0.075],
        [0.42, 0.15],
        [-0.42, 0.15],
      ],
      "#b5392c",
    );
    P(
      [
        [-0.52, -0.02],
        [0.535, -0.03],
        [0.53, -0.012],
        [-0.518, 0],
      ],
      "#f3ead2",
    );
  }
  x.shadowColor = "transparent";
  for (let i = 0; i < 7; i++) {
    const a = -0.46 + i * 0.15 + Math.sin(time * 5 + i) * 0.01;
    x.beginPath();
    x.ellipse(a, 0.18 + Math.sin(time * 6 + i * 2) * 0.008, 0.1, 0.022, 0, 0, 7);
    x.fillStyle = "rgba(255,255,255,.82)";
    x.fill();
  }
  x.restore();
}
