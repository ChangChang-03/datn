/** Print bilingual worksheets locally. Set NODE_PATH to a directory containing playwright-core. */
const fs = require('node:fs');
const { chromium } = require('playwright-core');
const root = 'data/english-extension';
const rows = JSON.parse(fs.readFileSync(root + '/plan.json', 'utf8'));
const css = `<meta charset="utf-8"><style>
  @page{size:A4;margin:16mm 17mm}
  *{box-sizing:border-box}
  body{margin:0;font:16px/1.48 Arial;color:#152f47}
  article{height:263mm;break-after:page;position:relative}
  article:last-child{break-after:auto}
  header,footer{font-size:13px;display:flex;align-items:center;justify-content:space-between;color:#246088}
  header{border-top:7px solid #156883;padding:14px 0;font-weight:bold}
  footer{position:absolute;bottom:0;left:0;right:0;border-top:1px solid #a7c8d7;padding:12px 0}
  h1{font-size:28px;line-height:1.25;margin:14px 0 19px}
  h2{font-size:18px;color:#03685b;margin:20px 0 5px}
  p{margin:6px 0 11px}
  section,blockquote{padding:14px 20px;margin:12px 0;border-radius:12px;background:#ebf4fc}
  blockquote{background:#e4f6f2;border-left:4px solid #007b67}
  aside{height:31px;border-bottom:1px solid #aec3ce}
  b{color:#154f7a}
  .list{font-size:15px;margin:9px 0}
</style>`;
const space = count => '<aside></aside>'.repeat(count);
function worksheet(r, prev, next) {
  const page = (label, body) => `<article><header>STUDYONLINE <span>Chương ${r.chapter_no} · Bài ${r.seq}</span></header>
  <main><b>${r.chapter_name}</b><h1>${r.title}</h1>${body}</main>
  <footer>${r.course}<span>${label}</span></footer></article>`;
  const prompt = page('Tự luyện', `
  <section>${r.rule}</section>
  <h2>01 &nbsp; Nghe và tìm bằng chứng</h2><p>Nghe phần luyện trong video trước khi xem bản chép lời. Ghi lại cụm từ quyết định câu trả lời.</p>
  <b>${r.question}</b>${space(2)}
  <h2>02 &nbsp; Khôi phục lời nói</h2><p>Điền nguyên văn cụm còn thiếu, sau đó đọc lại cả đoạn thành tiếng.</p>
  <blockquote>${r.gap}</blockquote>
  <h2>03 &nbsp; Vận dụng</h2><p>${r.task}</p>${space(3)}
  `);
  const solution = page('Đối chiếu', `
  <h2>Bản chép lời</h2><section>${r.passage}</section>
  <h2>Bằng chứng và lời giải</h2><p>${r.question}</p><p>${r.answer}</p>
  <p><b>Cụm cần điền</b> &nbsp; ${r.term}</p>
  <h2>Một cách trả lời</h2><p>${r.task}</p><blockquote>${r.model}</blockquote>
  <h2>Tự sửa và kết nối</h2>
  <p>Gạch chân chi tiết đáp ứng yêu cầu trong bài của bạn. Đổi một dữ kiện rồi viết lại câu sao cho vẫn hợp nghĩa.</p>
  ${prev ? '<p>Ôn lại bài “'+prev.title+'”. Chọn một cụm từ trong bài đó để mở rộng phần trả lời của bạn.</p>' : ''}
  ${next ? '<p><b>Tiếp theo</b> &nbsp; '+next.title+'</p>' : '<p><b>Bài tổng hợp</b> &nbsp; '+r.project+'</p>'}
  `);
  return prompt + solution;
}
function project(group) {
  const r = group.at(-1);
  const chapters = [...new Set(group.map(item=>item.chapter_name))];
  return `<article><header>STUDYONLINE <span>Thực hành tổng hợp</span></header>
  <main><h1>${r.course}</h1><section>${r.project}</section>
  <h2>Lộ trình từ bài đầu đến sản phẩm cuối</h2>
  ${chapters.map((name,i)=>'<p class="list"><b>'+(i+1)+' &nbsp; '+name+'</b> · '+group.filter(l=>l.chapter_name===name).map(l=>l.term).join(' / ')+'</p>').join('')}
  <h2>Chuẩn bị và thực hiện</h2>
  <p>Chọn ba cụm từ ở ba chương khác nhau. Lập dàn ý bằng tiếng Anh, sau đó viết bản hoàn chỉnh hoặc thu âm. Đổi vai với bạn học và thử trả lời một câu hỏi về chi tiết dễ nhầm nhất.</p>
  <h2>Thang tự kiểm tra · 10 điểm</h2>
  <p>4 điểm cho đủ yêu cầu và đúng dữ kiện. 3 điểm cho ba cụm từ dùng đúng ngữ cảnh. 2 điểm cho trình tự ý dễ theo dõi. 1 điểm cho việc chỉ ra và sửa được một lỗi trong bản đầu.</p>
  <blockquote>Gợi ý kết bài &nbsp; ${r.model}</blockquote></main>
  <footer>Phiếu dự án<span>${chapters.length} chương · ${group.length} bài</span></footer></article>`;
}
(async () => {
  const browser = await chromium.launch({channel:'chrome',headless:true});
  try {
    const page = await browser.newPage();
    await page.emulateMedia({media:'print'});
    fs.mkdirSync(root+'/notes',{recursive:true});
    async function print(key, html) {
      await page.setContent(css + html);
      const overflow = await page.evaluate(() => [...document.querySelectorAll('article')].map(a=>
        a.querySelector('main').getBoundingClientRect().bottom-a.querySelector('footer').getBoundingClientRect().top));
      if (Math.max(...overflow)>0) throw Error(key+' '+overflow);
      await page.pdf({path:root+'/notes/'+key+'.pdf',preferCSSPageSize:true,printBackground:true});
    }
    for (const slug of new Set(rows.map(r=>r.slug))) {
      const group = rows.filter(r=>r.slug===slug);
      await print(slug, project(group));
      for (const [i,r] of group.entries()) await print(r.key, worksheet(r,group[i-1],group[i+1]));
      console.log(slug,group.length);
    }
  } finally { await browser.close(); }
})().catch(err=>{console.error(err);process.exitCode=1});
