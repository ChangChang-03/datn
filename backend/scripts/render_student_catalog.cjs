// Run from backend with playwright-core on NODE_PATH and Chrome installed.
const fs = require('node:fs');
const {chromium} = require('playwright-core');
const dir = 'data/student-catalog';
const escape = s => s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const page=await browser.newPage();
    fs.mkdirSync(dir,{recursive:true});
    for (const track of JSON.parse(fs.readFileSync(dir+'/content.json','utf8'))) {
      for (const ch of track.chapters) for (const l of ch.lessons) {
        const body = [['Ghi nhớ',l.rule],['Tình huống mẫu',l.example],['Đến lượt bạn',l.practice],
          ['Đáp án tham khảo',l.answer],['Tự kiểm tra','Gạch chân từ khóa quyết định đáp án. Viết thêm một ví dụ mới theo tình huống của bạn và giải thích lựa chọn của mình.']];
        await page.setContent(`<!doctype html><meta charset="utf-8"><style>
          body {font: 16px/1.55 Arial; color:#193455; margin:0}
          header {border-top:7px solid #1d56a8;padding-top:18px;font-weight:bold;color:#2257a0}
          h1 {font-size:28px;line-height:1.2} h2 {font-size:17px;color:#08746c;margin:18px 0 5px}
          p {margin:0} section:nth-of-type(2),section:nth-of-type(4){background:#eff5fb;padding:12px 18px;margin-top:15px;border-radius:12px}
          section:nth-of-type(even) h2{margin:0 0 5px} footer{border-top:1px solid #bed0e7;padding-top:12px;margin-top:30px;font-size:13px}
        </style><header>StudyOnline &nbsp; / &nbsp; ${escape(track.title)}</header>
        <h1>${escape(l.title)}</h1>${body.map(([a,b])=>'<section><h2>'+a+'</h2><p>'+escape(b)+'</p></section>').join('')}
        <footer>${escape(ch.title)} · ${track.level}</footer>`);
        await page.pdf({path:dir+'/'+l.key+'.pdf',format:'A4',printBackground:true,margin:{top:'17mm',bottom:'17mm',left:'18mm',right:'18mm'}});
      }
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});