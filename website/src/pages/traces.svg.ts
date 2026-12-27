// Decorative curves echo the three independent activity lanes.
export function GET() {
  const ribbons = ["#48ecd3", "#398aff", "#a17aff"]
    .map((color, i) => {
      const paths = Array.from({ length: 32 }, (_, j) => {
        const n = j / 31;
        const d = [
          `M-10 ${148 + n * 120} C180 ${132 + n * 160} 215 ${445 - n * 90} 475 377 S900 410 1085 328 S1350 ${124 + n * 134} 1450 ${178 + n * 68}`,
          `M-10 ${350 - n * 96} C160 ${332 - n * 252} 232 ${163 + n * 260} 485 352 S876 455 1080 338 S1295 ${26 + n * 189} 1450 ${106 + n * 196}`,
          `M-10 ${391 - n * 74} C165 ${180 + n * 135} 266 ${253 + n * 109} 507 405 S934 316 1100 350 S1330 ${407 - n * 209} 1450 ${242 + n * 106}`,
        ][i];
        return `<path d="${d}" opacity="${j === 0 ? 0.92 : 0.19 + n * 0.26}" stroke-width="${j === 0 ? 1.5 : 0.75}"/>`;
      }).join("");
      return `<g stroke="${color}">${paths}</g>`;
    })
    .join("");
  return new Response(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 520" preserveAspectRatio="none" fill="none">${ribbons}</svg>`,
    { headers: { "Content-Type": "image/svg+xml" } },
  );
}
