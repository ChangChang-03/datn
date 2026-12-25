import { useCatalogRevision } from '../context/CatalogSyncContext.jsx';
import { lazy, Suspense, useEffect, useState } from 'react';
import { videoTime } from '../utils/videoDuration';
import { Link, useParams } from 'react-router-dom';
import CourseCard from '../components/common/CourseCard';
import CourseThumb from '../components/common/CourseThumb';
import { COURSE_LEVEL_LABELS } from '../components/common/CourseClassification';
import { useAuth } from '../hooks/useAuth';
import { courseService } from '../services/courseService';
import { chapterService } from '../services/chapterService';
import { isKidsCourse, isPictureQuiz } from '../utils/pictureQuiz';

const KidsQuizDiscovery = lazy(() => import('../components/KidsPictureQuiz.jsx')
  .then(({ KidsQuizDiscovery }) => ({ default: KidsQuizDiscovery })));

export default function PublicCourses() {
  const { courseId } = useParams();
  const revision = useCatalogRevision(courseId);
  const { user } = useAuth();
  const [result, setResult] = useState(null);

  useEffect(() => {
    let active = true;
    const id = Number(courseId);
    async function load() {
      try {
        const response = !courseId ? await courseService.getCourses()
          : Number.isSafeInteger(id) && id > 0 ? await courseService.getCourse(id) : null;
        if (!active) return;
        const course = response?.ok ? response.data?.data : null;
        setResult({ courseId, data: course });
        if (course?.can_access && isKidsCourse(course.slug)) {
          const chapters = await chapterService.getChapters(id).catch(() => null);
          const chapterRows = chapters?.data?.data;
          if (!active || !chapters?.ok || !Array.isArray(chapterRows)) return;
          const quizChapter = chapterRows.find((chapter) => chapter.review_question_count > 0
            && isPictureQuiz({ course_slug: course.slug, chapter_name: chapter.chapter_name }));
          if (quizChapter) setResult({ courseId, data: course, pictureQuizId: quizChapter.review_quiz_id });
        }
      } catch {
        if (active) setResult({ courseId, data: null });
      }
    }
    load();
    return () => { active = false; };
  }, [courseId, user?.id, revision]);

  const loading = !result || result.courseId !== courseId;
  const data = loading ? null : result.data;

  return (
    <main className="mx-auto w-full max-w-6xl px-4 py-12 sm:px-6">
      {loading && <p role="status">Đang tải khóa học…</p>}
      {!loading && !data && <p role="alert">Không tải được khóa học.</p>}
      {!courseId && Array.isArray(data) && (
        <>
          <h1 className="mb-6 text-3xl font-bold">Khám phá khóa học</h1>
          <div className="catalog-grid">
            {data.map((course) => (
              <CourseCard key={course.id} course={course} actions={
                <Link className="catalog-action" to={`/courses/${course.id}`}>Xem chi tiết</Link>
              } />
            ))}
          </div>
        </>
      )}
      {courseId && data && (
        <>
          <Link className="text-primary hover:underline" to="/courses">Tất cả khóa học</Link>
          <article className="mt-5 grid gap-6 rounded-2xl border border-slate-200 bg-white p-6 md:grid-cols-2">
            <CourseThumb src={data.thumbnail} alt={data.title} className="h-full max-h-96 w-full rounded-xl object-cover" />
            <div className="space-y-4">
              <div className="text-sm text-slate-500">{data.category_name} · {data.learning_levels?.length > 1 ? 'Cơ bản đến nâng cao' : COURSE_LEVEL_LABELS[data.level]}</div>
              <h1 className="text-3xl font-bold">{data.title}</h1>
              {isKidsCourse(data.slug) && (
                <Suspense fallback={null}>
                  <KidsQuizDiscovery quizId={result.pictureQuizId} />
                </Suspense>
              )}
              <p className="whitespace-pre-line text-slate-700">{data.description}</p>
              {data.audience && <p className="text-slate-700">Phù hợp với {data.audience}</p>}
              <p>{data.chapter_count} chương · {data.lesson_count} bài học · {data.document_count} bài có tài liệu
                {videoTime(data.video_duration) && ` · Thời lượng video ${videoTime(data.video_duration)}`}
              </p>
              <p className="text-2xl font-bold text-primary">
                {Number(data.price) > 0 ? `${Number(data.price).toLocaleString('vi-VN')} ₫` : 'Miễn phí'}
              </p>
              {data.can_access ? (
                <Link className="btn btn-primary" to={`/chapters?course_id=${data.id}`}>Vào khóa học</Link>
              ) : data.status === 'published' && Number(data.price) > 0 && (
                user?.role === 'student' ? (
                  <Link className="btn btn-primary" to={`/student/courses?buy=${data.id}`}>Mua khóa học</Link>
                ) : !user && (
                  <Link className="btn btn-primary" to="/login" state={{ purchaseCourseId: Number(data.id) }}>
                    Đăng nhập để mua
                  </Link>
                )
              )}
            </div>
          </article>
        </>
      )}
    </main>
  );
}
