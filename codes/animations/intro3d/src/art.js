// Everything flat is drawn here on a 2D canvas: the character, the labels and the laptop screen.
import * as THREE from "three";

const INK = "#1d2433";

function texture(width, height, draw) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  draw(canvas.getContext("2d"));
  const out = new THREE.CanvasTexture(canvas);
  out.colorSpace = THREE.SRGBColorSpace;
  out.anisotropy = 8;
  return out;
}

function shape(ctx, fill, path, line = 9) {
  ctx.beginPath();
  path();
  ctx.fillStyle = fill;
  ctx.fill();
  if (line) {
    ctx.lineWidth = line;
    ctx.strokeStyle = INK;
    ctx.stroke();
  }
}

function stroke(ctx, width, path, color = INK) {
  ctx.beginPath();
  path();
  ctx.lineWidth = width;
  ctx.lineCap = "round";
  ctx.strokeStyle = color;
  ctx.stroke();
}

// An original character: a student with a leaf-shaped hair tuft, round glasses and a mustard hoodie.
// mood: "calm", "warm" or "curious"
export function character(mood) {
  return texture(600, 900, (ctx) => {
    const skin = mood === "warm" ? "#e9a184" : "#e3ab84";
    // legs and shoes
    shape(ctx, "#3d4a68", () => ctx.roundRect(215, 620, 75, 200, 30));
    shape(ctx, "#3d4a68", () => ctx.roundRect(310, 620, 75, 200, 30));
    shape(ctx, "#f4f1ea", () => ctx.roundRect(188, 790, 112, 60, 28));
    shape(ctx, "#f4f1ea", () => ctx.roundRect(300, 790, 112, 60, 28));
    // arms
    const raised = mood === "curious";
    stroke(ctx, 70, () => { ctx.moveTo(205, 450); ctx.lineTo(150, 600); });
    stroke(ctx, 52, () => { ctx.moveTo(205, 450); ctx.lineTo(150, 600); }, "#e0a72e");
    const hand = raised ? [430, 370] : mood === "warm" ? [455, 330] : [450, 600];
    const elbow = mood === "calm" ? [450, 600] : [485, 505];
    stroke(ctx, 70, () => { ctx.moveTo(395, 450); ctx.lineTo(...elbow); ctx.lineTo(...hand); });
    stroke(ctx, 52, () => { ctx.moveTo(395, 450); ctx.lineTo(...elbow); ctx.lineTo(...hand); }, "#e0a72e");
    shape(ctx, skin, () => ctx.arc(150, 615, 32, 0, 7));
    shape(ctx, skin, () => ctx.arc(hand[0], hand[1], 32, 0, 7));
    // hoodie
    shape(ctx, "#e0a72e", () => ctx.roundRect(190, 400, 220, 260, [90, 90, 40, 40]));
    stroke(ctx, 8, () => { ctx.moveTo(272, 420); ctx.lineTo(265, 505); ctx.moveTo(328, 420); ctx.lineTo(335, 505); });
    // head and hair
    shape(ctx, skin, () => ctx.arc(300, 270, 145, 0, 7));
    shape(ctx, "#2b2a3a", () => {
      ctx.moveTo(155, 270);
      ctx.bezierCurveTo(140, 80, 460, 80, 445, 270);
      ctx.bezierCurveTo(400, 190, 330, 215, 290, 180);
      ctx.bezierCurveTo(260, 215, 195, 205, 155, 270);
    });
    shape(ctx, "#5bbf7a", () => {
      ctx.moveTo(300, 135);
      ctx.bezierCurveTo(300, 60, 360, 40, 400, 55);
      ctx.bezierCurveTo(390, 110, 350, 135, 300, 135);
    });
    // glasses and eyes
    for (const x of [242, 358]) {
      stroke(ctx, 9, () => ctx.arc(x, 285, 44, 0, 7));
      shape(ctx, INK, () => ctx.arc(x, mood === "curious" ? 275 : 288, 12, 0, 7), 0);
    }
    stroke(ctx, 9, () => { ctx.moveTo(286, 283); ctx.lineTo(314, 283); });
    // mouth
    if (mood === "calm") stroke(ctx, 10, () => ctx.arc(300, 340, 34, 0.25 * Math.PI, 0.75 * Math.PI));
    if (mood === "warm") stroke(ctx, 10, () => ctx.arc(300, 392, 28, 1.25 * Math.PI, 1.75 * Math.PI));
    if (mood === "curious") stroke(ctx, 10, () => ctx.arc(300, 362, 14, 0, 7));
    if (mood === "warm") {
      shape(ctx, "#7cc8ff", () => {
        ctx.moveTo(470, 180);
        ctx.bezierCurveTo(505, 235, 510, 270, 472, 272);
        ctx.bezierCurveTo(434, 270, 440, 235, 470, 180);
      }, 6);
    }
  });
}

export function label(text, color) {
  const size = 52;
  const probe = document.createElement("canvas").getContext("2d");
  probe.font = `600 ${size}px "Segoe UI"`;
  const width = Math.ceil(probe.measureText(text).width) + 60;
  const map = texture(width, 90, (ctx) => {
    ctx.fillStyle = "rgba(16,21,31,0.88)";
    ctx.beginPath();
    ctx.roundRect(3, 3, width - 6, 84, 24);
    ctx.fill();
    ctx.lineWidth = 6;
    ctx.strokeStyle = color;
    ctx.stroke();
    ctx.font = `600 ${size}px "Segoe UI"`;
    ctx.fillStyle = "#eef2f8";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, width / 2, 47);
  });
  return { map, aspect: width / 90 };
}

// Laptop screen: invented healthy dots; with `odd`, one dot lies outside them.
export function screen(shown, odd) {
  return texture(640, 400, (ctx) => {
    ctx.fillStyle = "#10151f";
    ctx.fillRect(0, 0, 640, 400);
    for (let i = 0; i < shown; i++) {
      const angle = i * 2.39996;
      const radius = 12 * Math.sqrt(i + 0.5);
      shape(ctx, "#5ab0ff", () => ctx.arc(230 + radius * Math.cos(angle) * 1.25, 215 + radius * Math.sin(angle), 9, 0, 7), 0);
    }
    stroke(ctx, 5, () => ctx.ellipse(230, 215, 130, 105, 0, 0, 7), "#5fd39a");
    ctx.font = '600 36px "Segoe UI"';
    ctx.fillStyle = "#5fd39a";
    ctx.fillText("healthy", 160, 70);
    if (odd) {
      shape(ctx, "#ffa23a", () => ctx.arc(510, 140, 18, 0, 7), 0);
      ctx.fillStyle = "#ffa23a";
      ctx.textAlign = "center";
      ctx.fillText("check", 510, 225);
      ctx.fillText("the unit", 510, 270);
    }
  });
}
