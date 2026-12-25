export const COURSE_LEVEL_LABELS = {
  beginner: 'Cơ bản',
  intermediate: 'Trung cấp',
  advanced: 'Nâng cao',
};

export function CategoryOptions({ categories, placeholder = 'Tất cả danh mục' }) {
  return <>
    <option value="">{placeholder}</option>
    {categories.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}
  </>;
}

export default function CourseClassification({ form, setForm, categories, required }) {
  return <>
    <div className="form-group">
      <label className="form-label" htmlFor="course-category">Danh mục</label>
      <select id="course-category" className="form-control" required={required} value={form.category_id}
        onChange={(event) => setForm({ ...form, category_id: event.target.value })}>
        <CategoryOptions categories={categories} placeholder="Chọn danh mục" />
      </select>
    </div>
    <div className="form-group">
      <label className="form-label" htmlFor="course-audience">Đối tượng phù hợp</label>
      <input id="course-audience" className="form-control" required={required} maxLength={200}
        placeholder="Ví dụ: Học sinh lớp 6–9" value={form.audience}
        onChange={(event) => setForm({ ...form, audience: event.target.value })} />
    </div>
    <div className="form-group">
      <label className="form-label" htmlFor="course-level">Trình độ</label>
      <select id="course-level" className="form-control" value={form.level}
        onChange={(event) => setForm({ ...form, level: event.target.value })}>
        {Object.entries(COURSE_LEVEL_LABELS).map(([level, label]) => <option key={level} value={level}>{label}</option>)}
      </select>
    </div>
  </>;
}
