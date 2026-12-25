// Run from backend after pathway_data.py. Print handbooks and extract lesson sections separately.
const fs=require('node:fs');
const {chromium}=require('playwright-core');
const base='data/student-catalog';
const special=process.env.SPECIALIST==='1'; const dest=base+(special?'/specialist':'/pathways');
const read=name=>fs.readFileSync(name,'utf8').trim();
const split=s=>s.trim().split(/\r?\n/);
const extras=Object.fromEntries(read(special?'scripts/specialist_practice.txt':'scripts/pathway_practice.txt').split('#').filter(Boolean).map(s=>{
  const [name,...rows]=split(s);
  return [name,rows.map(row=>row.split('|'))];
}));
const original=Object.fromEntries(split(read('scripts/student_voice.txt')).map(s=>{
  const [key,...data]=s.split('|');
  return [key,data.map(x=>x.replaceAll('C V','CV'))];
}));
const projects={
  'on-thi-nhap-mon':'Viết một thông báo đổi lịch kiểm tra gồm hạn đăng ký, giờ thi và phòng mới. Soạn ba câu hỏi có đáp án dựa trên thông báo.',
  'ung-tuyen-thuc-tap':'Soạn email ứng tuyển thực tập và lời giới thiệu 30 giây. Chọn một yêu cầu có trong tin tuyển dụng và đưa dẫn chứng từ trải nghiệm của bạn.',
  'viet-hoc-thuat':'Trong một khảo sát tự nguyện, 18 trong 30 người muốn thư viện mở muộn hơn. Viết một đoạn có số liệu, giới hạn của mẫu và đề xuất.',
  'dam-phan-du-an':'Viết biên bản thỏa thuận giao hàng có điều kiện, người chịu trách nhiệm, rủi ro và một quyết định đang chờ phê duyệt.'
};
const style=`<meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;font:15px/1.42 Arial;color:#18314c}article{height:260mm;position:relative;break-after:page}article:last-of-type{break-after:auto}
header,footer{display:flex;align-items:center;justify-content:space-between;font-size:13px;color:#285895}
header{border-top:7px solid #1b5099;padding-top:13px;font-weight:700}footer{position:absolute;bottom:0;width:100%;padding-top:12px;border-top:1px solid #c0cede}
h1{margin:22px 0 12px;font-size:29px;line-height:1.22}h2{color:#087669;font-size:18px;margin:20px 0 7px}
p{margin:6px 0 10px}section,blockquote{padding:16px 18px;background:#eff4fd;border-radius:10px;margin:12px 0}
blockquote{background:#eff9f6;border-left:4px solid #087669}aside{height:31px;border-bottom:1px solid #bccfe2}
b{color:#17488b}.muted{font-size:14px;color:#465f78}li{margin:9px 0}strong{font-size:20px}
</style>`;
const lines=n=>'<aside></aside>'.repeat(n);
function cloze(s){
  const lost=[];
  const text=s.replace(/[A-Za-z]+(?:'[a-z]+)?/g,word=>{
    if(word.length<4 || lost.length===4)return word;
    lost.push(word);
    return '('+lost.length+') ______';
  });
  return [text,lost.join(' · ')];
}
function print(t){
  const pages=[];
  function add(title,body,label){
    pages.push(`<article><header>STUDYONLINE <span>${label}</span></header><main><h1>${title}</h1>${body}</main>
    <footer>${t.title}<span>${pages.length+1} / 25</span></footer></article>`);
  }
  const lessons=t.chapters.flatMap(ch=>ch.lessons);
  const project=t.project||projects[t.slug];
  if(!project||extras[t.slug].length!==4)throw Error(t.slug);
  add(t.title,`<section>${t.description}</section><h2>Lịch tự học đề xuất</h2>
    <p>Mỗi buổi dành 5 phút ôn từ, 10 phút nghe và đọc, 10 phút viết hoặc nói, 5 phút đối chiếu và sửa lỗi.</p>
    ${lessons.map((l,i)=>'<p><b>Trang '+(2+6*i)+' · </b>'+l.title+'</p>').join('')}
    <h2>Bài thực hành cuối khóa</h2><blockquote>${project}</blockquote>
    <h2>Tiêu chí tự đánh giá</h2><ul><li>Đủ thông tin theo yêu cầu và đúng tình huống.</li>
    <li>Dùng ít nhất hai cụm từ đã học, đúng nghĩa và cấu trúc.</li>
    <li>Nói hoặc viết mạch lạc, người nhận biết cần làm gì tiếp theo.</li></ul>
    <p class="muted">Hoàn thành từng quiz chương trên website. Sau buổi 4, làm bài kiểm tra cuối khóa và đối chiếu những chủ đề cần ôn.</p>`,t.level.toUpperCase());
  lessons.forEach((l,i)=>{
    const [term,meaning,example,task,key]=extras[t.slug][i];
    const [intro,speech,prompt,answer,tip]=l.voice||original[l.key];
    const tag='BUỔI 0'+(i+1)+'  /  '+t.chapters[Math.floor(i/2)].title;
    const [blank,solution]=cloze(speech);
    const [answerBlank,answerWords]=cloze(answer);
    const phrase=l.term?'<p><b>'+l.term+'</b> · '+l.meaning+'</p>':'';
    add(l.title,`<h2>Điểm cần nắm</h2><section>${l.rule}</section>
      <h2>Mẫu trong ngữ cảnh</h2><blockquote>${l.example}</blockquote>
      <h2>Tự phân tích</h2><p>Gạch chân chi tiết quan trọng nhất trong mẫu. Viết lại bằng tiếng Việt, giữ nguyên đối tượng, thời gian và mức độ chắc chắn.</p>${lines(3)}
      <h2>Câu hỏi định hướng</h2><p>${l.practice}</p>${lines(2)}<p class="muted">Hoàn thành trước khi đọc lời giải cuối buổi.</p>`,tag);
    add('Từ vựng trong tình huống',`<p>${l.title}</p><section>${phrase}<strong>${term}</strong> · ${meaning}<p>${example}</p></section>
      <h2>Nhớ lại theo ngữ cảnh</h2><p>Che khung từ ở trên. Hoàn thành câu bằng cụm từ phù hợp.</p>
      <blockquote>${example.replace(new RegExp(term+'(?:d|s)?\\b','i'),'__________')}</blockquote>
      ${l.gap?'<p>'+l.gap+'</p>':''}
      <h2>Chuyển tình huống</h2><p>Thay nhân vật hoặc mốc thời gian. Viết một câu mới dùng “${term}”, sau đó chuyển thành câu hỏi để bạn học trả lời.</p>${lines(4)}
      <p class="muted">Đối chiếu với mẫu. Kiểm tra vị trí cụm từ và dạng động từ khi đổi chủ ngữ.</p>`,tag);
    add('Nghe và ghi thông tin',`<p>${l.title}</p><section>${intro}</section>
      <h2>Lượt 1 · Nắm ý chính</h2><p>Mở video của bài, chỉ nghe âm thanh ở phần 02. Viết một câu tóm tắt điều người nói muốn truyền đạt.</p>${lines(2)}
      <h2>Lượt 2 · Điền từ theo đúng thứ tự</h2><blockquote>${blank}</blockquote>
      <h2>Lượt 3 · Trả lời bằng tiếng Anh</h2><p>${prompt}</p>${lines(3)}
      <p class="muted">Nghe lại trước khi xem đáp án. Khoanh các từ bạn nghe được nhưng chưa hiểu.</p>`,tag);
    add('Thực hành có hướng dẫn',`<p>${l.title}</p><h2>Tình huống mới</h2><section>${task}</section>
      <h2>Chuẩn bị</h2><p>Viết hai ý bắt buộc và một cụm từ hữu ích. Gợi ý từ vựng: <b>${term}</b> (${meaning}).</p>${lines(2)}
      <h2>Phiên bản của bạn</h2><p>Viết bằng tiếng Anh trước khi ghi âm. Dùng thông tin giả định nếu cần bảo vệ dữ liệu cá nhân.</p>${lines(6)}
      <h2>Kiểm tra chéo</h2><p>Nhờ một bạn đọc câu trả lời và nói lại điều họ hiểu. Ghi lại chỗ dễ gây hiểu nhầm.</p>${lines(1)}`,tag);
    add('Luyện nói và sửa lỗi',`<p>${l.title}</p><h2>Hoàn thành lời giải thích</h2>
      <p>Nghe phần cuối video và điền cụm từ còn thiếu. Chú ý cách người nói giải thích lựa chọn.</p>
      <blockquote>${answerBlank}</blockquote>
      <h2>Đọc nối tiếp</h2><p>Chia câu dưới đây thành các cụm nghĩa bằng dấu gạch chéo. Đọc chậm một lần rồi lặp lại ở tốc độ tự nhiên.</p>
      <section>${speech}</section><h2>Đổi vai</h2>
      <p>Bạn A đọc mẫu, bạn B nêu yêu cầu “${prompt}”. Trả lời mà không nhìn giấy, sau đó đổi vai và đổi một chi tiết.</p>
      <h2>Nhật ký sửa lỗi</h2><p>Ghi từ nghe nhầm, dạng đúng và một câu tự đặt với từ đó.</p>${lines(3)}`,tag);
    add('Đáp án và vận dụng',`<h2>Bài mẫu</h2><p>${l.answer}</p>
      <h2>Điền từ và nghe hiểu</h2><p>${example}</p>${l.gap?'<p>'+l.gap.replace('___',l.term)+'</p>':''}
      <p><b>Phần 02</b> · ${solution}</p><p><b>Phần 04</b> · ${answerWords}</p>
      <blockquote>${answer}</blockquote><h2>Đáp án tình huống mới</h2><section>${key}</section>
      <h2>${i===3?'Hoàn thành dự án':'Chuẩn bị cho dự án'}</h2><p>${project}</p>
      <p class="muted">${i===3?'Tự chấm theo ba tiêu chí trang đầu, sau đó làm quiz cuối khóa.':'Ghi một ý từ bài hôm nay có thể dùng trong sản phẩm cuối khóa.'}</p>`,tag);
  });
  return style+pages.join('');
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  const page=await browser.newPage();
  const all=special?JSON.parse(read(dest+'/content.json')):[...JSON.parse(read(base+'/content.json')),...JSON.parse(read(dest+'/content.json'))];
  for(const t of all){
   await page.setContent(print(t));
   const overflow=await page.evaluate(()=>Array.from(document.querySelectorAll('article')).map((el,i)=>[i+1,el.querySelector('main').getBoundingClientRect().bottom-el.querySelector('footer').getBoundingClientRect().top]).filter(([,n])=>n>=0));
   if(overflow.length)throw Error(t.slug+JSON.stringify(overflow));
   await page.pdf({path:dest+'/'+t.slug+'-workbook.pdf',format:'A4',printBackground:true,margin:{top:'16mm',bottom:'16mm',left:'18mm',right:'18mm'}});
   console.log(t.slug);
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});