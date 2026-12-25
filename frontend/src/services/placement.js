import client from '../api/axiosClient';
import '../assets/css/placement.css';

export const skills = { vocabulary: 'Từ vựng', grammar: 'Ngữ pháp', reading: 'Đọc hiểu', listening: 'Nghe hiểu' };
export const difficulties = { easy: 'Dễ', medium: 'Trung bình', hard: 'Khó' };
export async function placement(path = '', body) {
  const url = '/api/placement' + path;
  const config = { timeout: path === '/generate' ? 90000 : 12000 };
  const res = await (body ? client.post(url, body, config) : client.get(url, config));
  if (!res?.ok || !res.data?.success) throw new Error(res?.data?.message || 'Không thể kết nối máy chủ. Vui lòng thử lại.');
  return res.data.data;
}
