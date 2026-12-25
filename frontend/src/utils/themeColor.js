// Biểu đồ Chart.js vẽ trên canvas nên không hiểu var(--primary).
// Hàm này đọc giá trị thật của biến --primary (khai báo trong studyonline.css),
// để biểu đồ đổi màu theo khi đổi màu chủ đạo.
export function primaryColor(alpha = 1) {
  const color = getComputedStyle(document.documentElement).getPropertyValue('--primary').trim() || '#2563eb';
  if (alpha >= 1) return color;

  // Có độ trong suốt: đổi mã hex (#2563eb hoặc #26e) sang rgba(r, g, b, alpha)
  const hex = color.replace('#', '');
  if (!/^([0-9a-f]{3}|[0-9a-f]{6})$/i.test(hex)) return color;
  const full = hex.length === 3 ? [...hex].map((c) => c + c).join('') : hex;
  const n = parseInt(full, 16);
  return `rgba(${n >> 16}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
}
