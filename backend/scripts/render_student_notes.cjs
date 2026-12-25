// Chrome creates a printable listening companion for each of the four new courses.
const fs = require('node:fs');
const {chromium} = require('playwright-core');
const dir = 'data/student-catalog';
const escape = s => s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const scripts = new Map(fs.readFileSync('scripts/student_voice.txt','utf8').trim().split(/\r?\n/).map(line=>{
  const [key,...parts]=line.split('|');
  return [key,parts.map(s=>escape(s.replaceAll('C V','CV')))];
}));
const projects={
  'on-thi-nhap-mon':['Viết thông báo đổi lịch thi gồm ngày, phòng cũ, phòng mới và hạn xác nhận. Nhờ bạn cùng lớp đọc lại để kiểm tra có hiểu nhầm mốc nào không.',
    'The exam on Thursday has moved from Room 8 to Room 12. Please confirm your attendance by Tuesday.'],
  'ung-tuyen-thuc-tap':['Soạn thư ứng tuyển cho một vị trí thực tập có thật. Chọn một yêu cầu trong tin và đưa bằng chứng từ dự án của bạn. Không dùng thành tích không có thật.',
    'I am applying for the operations internship. I used a spreadsheet to coordinate volunteers at a career fair. Please find my CV attached.'],
  'viet-hoc-thuat':['Viết ba câu từ tình huống giả định sau. 18 trong 30 sinh viên tự nguyện tham gia một khảo sát muốn mở thư viện lâu hơn. Hãy nêu số liệu, một giới hạn và một đề xuất.',
    'Eighteen of thirty respondents preferred longer opening hours. The volunteers may not represent all students. A larger survey could help assess demand.'],
  'dam-phan-du-an':['Tóm tắt một cuộc họp bằng ba câu. Chỉ có thể ra mắt thứ Sáu nếu kiểm thử xong thứ Tư. Mai sẽ cập nhật kết quả. Ngân sách còn chờ duyệt.',
    'We can launch on Friday provided that testing is complete by Wednesday. Mai will circulate the results on Wednesday. Budget approval is still pending.']
};
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const page=await browser.newPage();
    for(const t of JSON.parse(fs.readFileSync(dir+'/content.json','utf8'))){
      const lessons=t.chapters.flatMap(c=>c.lessons);
      const project=projects[t.slug];
      const body=lessons.map((l,i)=>{
        const s=scripts.get(l.key);
        return `<article><header>STUDYONLINE &nbsp; / &nbsp; LUYỆN NGHE &nbsp; · &nbsp; 0${i+1}</header>
        <h1>${escape(l.title)}</h1><strong>${s[4]}</strong>
        <h2>01 &nbsp; Nghe lần đầu</h2><p>Che phần lời đọc, nghe video và ghi lại hai cụm từ quan trọng. Mở lại để so sánh.</p>
        <h2>02 &nbsp; Đọc theo từng câu</h2><p>${s[0]}</p><blockquote>${s[1]}</blockquote>
        <h2>03 &nbsp; Tự trả lời</h2><p>${s[2]}</p><aside></aside><aside></aside>
        <h2>04 &nbsp; Đối chiếu</h2><p>${s[3]}</p>
        <footer>${escape(t.title)} &nbsp; · &nbsp; Phiếu thực hành ở trang kế tiếp</footer></article>`;
      }).join('');
      await page.setContent(`<!doctype html><meta charset="utf-8"><style>
        body{margin:0;color:#142f51;font:16px/1.5 Arial}
        article{break-after:page} article:last-child{break-after:auto}
        header{border-top:7px solid #184898;padding-top:18px;color:#164d9d;font-weight:bold;letter-spacing:1px}
        h1{font-size:28px;line-height:1.2;margin:20px 0 12px} h2{font-size:17px;margin:20px 0 4px;color:#106b65}
        p{margin:4px 0 10px} blockquote{margin:12px 0;padding:14px;background:#eef5ff;border-left:4px solid #1557aa}
        aside{height:28px;border-bottom:1px solid #b8c5d7}footer{margin-top:26px;color:#435977;font-size:14px}
        </style>${body}<article><header>STUDYONLINE &nbsp; / &nbsp; BÀI TẬP TỔNG HỢP</header><h1>${escape(t.title)}</h1>
        <h2>Thử thách cuối khóa</h2><p>${project[0]}</p>${'<aside></aside>'.repeat(6)}
        <h2>Bài mẫu</h2><blockquote>${project[1]}</blockquote>
        <h2>Tự đánh giá</h2><p>1. Gạch chân thông tin chính và đối chiếu với đề bài.</p><p>2. Khoanh ít nhất hai cụm từ đã học. Kiểm tra chủ ngữ, thì và mốc thời gian.</p>
        <p>3. Đọc lại thành tiếng. Viết một phiên bản khác bằng lời của bạn rồi làm bài kiểm tra cuối khóa trên web.</p></article>`);
      await page.pdf({path:dir+'/'+t.slug+'-notes.pdf',format:'A4',printBackground:true,margin:{top:'16mm',bottom:'16mm',left:'18mm',right:'18mm'}});
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});