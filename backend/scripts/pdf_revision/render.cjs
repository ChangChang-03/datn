/** Render the approved lesson and course plan as searchable A4 pages. Run from backend/. */
const fs = require('node:fs');
const { chromium } = require('playwright-core');
const dir = 'data/pdf-revision';
const {courses, documents} = JSON.parse(fs.readFileSync(dir+'/plan.json', 'utf8'));
const courseMap = new Map(courses.map(course=>[course.id,course]));
const lessonMap = new Map(courses.flatMap(course=>course.chapters)
  .flatMap(chapter=>chapter.lessons).map(lesson=>[lesson.id,lesson]));
const escape = value => String(value ?? '').replace(/[&<>"']/g,
  ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[ch]);
const p = value => '<p>'+escape(value).replaceAll('\n','<br>')+'</p>';
const title = value => '<h2>'+escape(value)+'</h2>';
const box = (value,style='note') => '<blockquote class="'+style+'">'+escape(value).replaceAll('\n','<br>')+'</blockquote>';
const list = values => '<ol>'+values.map(value=>'<li>'+escape(value)+'</li>').join('')+'</ol>';
const bullet = values => '<ul>'+values.map(value=>'<li>'+escape(value)+'</li>').join('')+'</ul>';
const field = (label,value) => '<p><strong>'+escape(label)+'</strong> '+escape(value).replaceAll('\n','<br>')+'</p>';
const paper = `
<meta charset="utf-8"><html lang="vi"><style>
  @page { size: A4; margin: 14mm 17mm; }
  * {box-sizing:border-box}
  body {margin:0; color:#132f44; font: 14px/1.43 "Segoe UI", Arial, sans-serif}
  article {height:268mm; position:relative; break-after:page}
  article:last-child {break-after:auto}
  header,footer {display:flex; justify-content:space-between; gap:1rem; font-size:12px; color:#405c70}
  header {padding:10px 0 14px; border-top:6px solid #0c665f; align-items:flex-start}
  header b {font-weight:800; letter-spacing:.13em; color:#0a5a56}
  header span {max-width:80%; text-align:right}
  footer {position:absolute; bottom:0; width:100%; padding:10px 0; border-top:1px solid #c3d4df}
  footer span:last-child {white-space:nowrap}
  h1 {font-size:29px; line-height:1.16; margin:2px 0 14px; letter-spacing:-.02em}
  h2 {font-size:17px; line-height:1.2; color:#095952; margin:17px 0 5px}
  h3 {font-size:15px; margin:0 0 4px; line-height:1.28}
  p {margin:4px 0 8px}
  ul,ol {margin:5px 0 12px; padding-left:24px}
  li {margin-bottom:5px}
  .eyebrow {font-size:12px;color:#1c6174;font-weight:750;margin-bottom:6px}
  blockquote {margin:5px 0 10px; padding:10px 13px; background:#f0f6f9; border-left:3px solid #55788e}
  blockquote.example {background:#e8f4ef;border-color:#168374}
  section {margin:10px 0; padding:10px 12px; border:1px solid #ccdce3; border-radius:8px}
  .choice {display:grid; grid-template-columns:1fr 1fr; gap:4px 12px; list-style:none; padding-left:0}
  .lines {display:grid; gap:19px; padding:12px 0 3px}
  .lines i {border-bottom:1px solid #9cb5c5}
  .toc {display:grid; gap:3px;padding-left:0;list-style:none}
  .toc li {border-bottom:1px solid #dce7ee;padding:4px 0;display:flex;justify-content:space-between;gap:10px}
  .toc span {flex-shrink:0; font-variant-numeric:tabular-nums}
  .toc a {color:#095952; text-decoration:none}
  strong {color:#114866}
</style>`;
const lines = count => '<div class="lines" aria-hidden="true">'+Array(count).fill('<i></i>').join('')+'</div>';
const entry = (heading, subtitle, html) => ({heading,subtitle,html});

function lessonPages(course, lesson) {
  const {chapter_no:ch,seq,title:lessonTitle,quiz} = lesson;
  const all = course.chapters.flatMap(chapter=>chapter.lessons);
  const i = all.findIndex(l=>l.id===lesson.id);
  const next = all[i+1];
  const unit = `Chương ${ch} · Bài ${seq} · ${lesson.chapter_name}`;
  const ref = next ? `Chương ${next.chapter_no}, bài ${next.seq} · ${next.title}. ${next.objective}` :
    `Mở phiếu dự án của khóa. ${course.project.objective}`;
  return [
    entry(lessonTitle,unit,
      title('Mục tiêu bài học')+p(lesson.objective)+title('Kiến thức trọng tâm')+p(lesson.rule)+
      title('Ví dụ có phân tích')+box(lesson.example,'example')+p(lesson.analysis)+
      title('Từ hoặc cấu trúc trong video')+field('Cụm cần nghe',lesson.term)+
      p('Đọc lại ví dụ thành tiếng. Khi xem video, đánh dấu chỗ cụm từ xuất hiện và ghi phần thông tin giúp trả lời câu hỏi.')+
      title('Cách dùng phiếu')+
      '<ul><li>Trang 2 có câu hỏi theo video, bài kiểm tra và yêu cầu vận dụng.</li><li>Trang 3 có bản chép lời, phân tích đáp án và mẫu để tự sửa.</li><li>Các trang sau giữ bản chép lời và bài luyện của tài liệu phát hành trước.</li></ul>'),
    entry('Luyện tập',lessonTitle,
      title('1. Nghe và tìm bằng chứng')+p(lesson.question)+
      p('Xem phần có tình huống dưới đây trong video. Viết đáp án bằng một câu tiếng Anh và ghi cụm từ làm căn cứ.')+lines(1)+
      title('2. Khôi phục câu')+box(lesson.gap)+
      title('3. Kiểm tra cách hiểu')+p(quiz.prompt)+
      '<ul class="choice">'+quiz.choices.map((choice,index)=>'<li><strong>'+('ABCD'[index])+'.</strong> '+escape(choice)+'</li>').join('')+'</ul>'+
      title('4. Vận dụng')+p(lesson.task)+lines(2)),
    entry('Lời giải và mẫu vận dụng',lessonTitle,
      title('1–2. Bản chép lời và bằng chứng')+box(lesson.passage,'example')+
      p(lesson.answer)+field('Cụm cần điền',lesson.term)+
      title('3. Đáp án kiểm tra')+field(quiz.correct+'.',quiz.choices['ABCD'.indexOf(quiz.correct)])+p(quiz.why)+
      title('4. Một cách trả lời')+box(lesson.model,'example')+
      p('Đối chiếu câu trả lời với tình huống ở trang 2. Kiểm tra chi tiết, cụm từ mục tiêu và cách nối ý. Sửa một chỗ chưa rõ rồi đọc lại.')+
      title('Bài tiếp theo')+p(ref)),
  ];
}

function handbookPages(course, workbook) {
  const {chapters, project} = course;
  const toc = chapters.map((ch,i)=>'<li><a href="#page-'+(i+2)+'"><b>'+
    escape(`Chương ${ch.no} · ${ch.name}`)+'</b></a><span>'+String(i+2).padStart(2,'0')+'</span></li>');
  const overview = entry(course.title,
    workbook ? 'Sổ luyện tập theo chương' : 'Giáo trình và mục lục',
    title('Mục tiêu khóa học')+p(course.intro)+
    (course.audience?field('Đối tượng phù hợp',course.audience):'')+
    title('Mục lục')+'<ul class="toc">'+toc.join('')+
    '<li><a href="#page-'+(chapters.length+2)+'"><b>Thực hành tổng hợp</b></a><span>'+
    String(chapters.length+2).padStart(2,'0')+'</span></li></ul>'+
    p('Dùng mục lục hoặc dấu trang của PDF để tìm chương. Phiếu từng bài mở từ đề cương khóa học.'));
  const units = chapters.map(chapter=>entry('Chương '+chapter.no+' · '+chapter.name,
    workbook?'Tự luyện theo bài':'Kế hoạch học và ví dụ',
    chapter.lessons.map(l=>'<section><h3>'+escape('Bài '+l.seq+' · '+l.title)+'</h3>'+
      field('Mục tiêu',l.objective)+
      (workbook ? field('Tình huống',l.task)+lines(1)+field('Mẫu đối chiếu',l.model) :
                  box(l.example,'example')+p(l.analysis))+'</section>').join('')+
    title('Kết thúc chương')+
    p(workbook?'Sau khi tự làm, đối chiếu mẫu của từng bài rồi sửa các chi tiết bị bỏ sót. Mở bộ câu hỏi ôn chương để kiểm tra lại.' :
      'Thực hiện yêu cầu vận dụng theo thứ tự các bài. Mở bộ câu hỏi ôn chương sau khi giải thích được vì sao mỗi ví dụ dùng cấu trúc đó.')));
  return [overview,...units,entry('Thực hành tổng hợp',course.title,
    box(project.objective,'example')+
    title('Tình huống và dữ kiện')+p(project.situation)+bullet(project.evidence)+
    title('Các phần cần nộp')+list(project.steps)+
    p('Mở tài liệu Dự án tổng hợp để xem cách triển khai mẫu và tiêu chí tự đánh giá.'))];
}

function projectPages(course) {
  const project = course.project;
  return [
    entry('Đề bài và dữ kiện',course.title,
      title('Mục tiêu')+box(project.objective,'example')+
      title('Tình huống mô phỏng')+p(project.situation)+bullet(project.evidence)+
      title('Sản phẩm cần hoàn thành')+list(project.steps)+
      title('Chương cần ôn')+bullet(course.chapters.slice(-3).map(ch=>`Chương ${ch.no} · ${ch.name}`))),
    entry('Sản phẩm mẫu',course.title,
      p('So sánh từng phần trong bài làm với sản phẩm dưới đây. Kiểm tra dữ kiện và phạm vi diễn đạt trước khi chỉnh văn phong.')+
      project.solution.map((sample,i)=>title('Phần '+(i+1))+box(sample,'example')).join('')+
      title('Thử tình huống mới')+
      p('Thay một dữ kiện ảnh hưởng đến quyết định. Sửa toàn bộ các câu liên quan để phần nói, thư hoặc báo cáo vẫn nhất quán.')),
    entry('Tiêu chí tự đánh giá',course.title,
      p('Chấm mỗi tiêu chí 0–2 điểm. Ghi 2 điểm khi đáp ứng đủ, 1 điểm khi còn thiếu một phần và 0 điểm khi thiếu toàn bộ hoặc dùng sai dữ kiện.')+
      list(project.scoring)+title('Sửa sau khi chấm')+
      p('Chọn tiêu chí thấp nhất, đánh dấu câu cần sửa, rồi viết lại câu này và ghi lý do sửa.')+lines(6)),
  ];
}

function html(course,pages) {
  return paper+pages.map(({heading,subtitle,html},i)=>
    `<article id="page-${i+1}"><header><b>STUDYONLINE</b><span>${escape(course.title)}</span></header>
    <main><div class="eyebrow">${escape(subtitle)}</div><h1>${escape(heading)}</h1>${html}</main>
    <footer><span>Học liệu tiếng Anh · Tháng 12/2026</span><span>Trang ${i+1} / ${pages.length}</span></footer></article>`
  ).join('')+'</html>';
}

(async()=>{
  const browser = await chromium.launch({channel:'chrome', headless:true});
  const outlines = {};
  fs.mkdirSync(dir+'/rendered',{recursive:true});
  async function run(queue){
    const page = await browser.newPage();
    await page.emulateMedia({media:'print'});
    try {
      for(let doc; (doc=queue.shift());){
        const course = courseMap.get(doc.course_id);
        const pages = doc.kind==='lesson'?lessonPages(course,lessonMap.get(doc.lesson_id)):
          doc.kind==='project'?projectPages(course):handbookPages(course,doc.kind==='workbook');
        await page.setContent(html(course,pages));
        const overflow = await page.evaluate(() => [...document.querySelectorAll('article')].map(a=>
          a.querySelector('main').getBoundingClientRect().bottom-a.querySelector('footer').getBoundingClientRect().top));
        if(Math.max(...overflow)>0) throw new Error(doc.id+' text exceeds printable area '+overflow);
        await page.pdf({path:dir+'/rendered/'+doc.id+'.pdf', preferCSSPageSize:true, printBackground:true, tagged:true});
        outlines[doc.id] = pages.map(p=>p.heading);
      }
    } finally { await page.close(); }
  }
  try{
    const queue = documents.slice();
    await Promise.all([run(queue),run(queue),run(queue)]);
    fs.writeFileSync(dir+'/outlines.json',JSON.stringify(outlines));
    console.log('Rendered',Object.keys(outlines).length,'PDFs');
  }finally{await browser.close()}
})().catch(error=>{ console.error(error); process.exitCode=1; });
