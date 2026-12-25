import axiosClient from '../api/axiosClient';
import { signalCatalogChange } from './catalogChanges';

// Gọi API khóa học: lấy danh sách (lọc theo quyền ở backend), lấy 1 khóa, thêm / sửa / xóa
export const courseService = {
  getRevisions(signal) {
    return axiosClient.get('/api/courses/revisions', { signal, timeout: 8000 });
  },
  getCategories() {
    return axiosClient.get('/api/course-categories');
  },
  createCategory(data) {
    return signalCatalogChange(axiosClient.post('/api/course-categories', data));
  },
  updateCategory(id, data) {
    return signalCatalogChange(axiosClient.put('/api/course-categories', data, { params: { id } }));
  },
  deleteCategory(id) {
    return signalCatalogChange(axiosClient.delete('/api/course-categories', { params: { id } }));
  },
  getCourses() {
    return axiosClient.get('/api/courses');
  },
  getCourse(id) {
    return axiosClient.get(`/api/courses?id=${id}`);
  },
  getMaterials(courseId) {
    return axiosClient.get(`/api/courses/materials?course_id=${courseId}`);
  },
  createCourse(data) {
    return signalCatalogChange(axiosClient.post('/api/courses', data));
  },
  updateCourse(data) {
    return signalCatalogChange(axiosClient.put('/api/courses', data));
  },
  deleteCourse(id) {
    return signalCatalogChange(axiosClient.delete(`/api/courses?id=${id}`));
  },
};
