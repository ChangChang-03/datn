const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {fixtures, files} = JSON.parse(fs.readFileSync(0, 'utf8'));
const origin = 'http://localhost:5173';
const base = 'data/english-extension';
const clock = s => new Date(s*1000).toISOString().slice(s>=3600?11:14,19);

async function check(browser, {role, id, cid, lesson, responses}) {
  const page = await browser.newPage({viewport:{width:1366,height:900}});
  const errors = [];
  page.on('pageerror', e=>errors.push(e.message));
  page.setDefaultTimeout(12000);
  await page.addInitScript(({role,id})=>{
    localStorage.setItem('user',JSON.stringify({role,id,fullname:'StudyOnline QA'}));
    localStorage.setItem('token','fixture');
  },{role,id});
  // Feed read-only responses from the FastAPI route functions. Fetch signed files from the live server.
  await page.route('http://127.0.0.1:8080/api/**', async route=>{
    const url = new URL(route.request().url());
    if(url.pathname==='/api/lessons/media') return route.continue();
    const data = responses[url.pathname + url.search] ?? [];
    await route.fulfill({json:{success:true,data}});
  });
  const student = role==='student';
  const course = responses['/api/courses?id='+cid];
  try {
    await page.goto(origin+(student?'/student/my-courses':'/'+role+'/courses'));
    const card = page.locator('[data-course-id="'+cid+'"]');
    await card.waitFor();
    const metrics = await card.locator('.catalog-card-metrics').first().innerText();
    assert(metrics.includes(course.chapter_count+' chương') && metrics.includes(course.lesson_count+' bài học')
        && metrics.includes(clock(course.video_duration)), metrics);
    const link = card.locator('a[href*="chapters?"]');
    if (await link.count()) await link.first().click();
    else await card.getByRole('button',{name:'Quản lý',exact:true}).click();
    const sections = page.locator(student?'.chapter-item':'.tree-chapter');
    await sections.last().waitFor();
    assert.equal(await sections.count(),course.chapter_count);
    assert.equal(await page.locator(student?'.lesson-row[href^="/lesson?"]':'.tree-lesson-item').count(),course.lesson_count);
    assert((await sections.last().innerText()).includes(lesson.title) || student);
    if (role==='admin') assert.equal(await page.locator('.tree-chapter .btn-outline').count(),0);
    for(const width of [1366,390]){
      await page.setViewportSize({width,height:900});
      await sections.last().scrollIntoViewIfNeeded();
      await page.screenshot({path:base+'/'+role+'-'+width+'.png',animations:'disabled'});
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),role+' overflow '+width);
    }
    await page.setViewportSize({width:1366,height:900});
    if(student){
      await sections.last().locator('.chapter-header').click();
      await page.locator('a[href="/lesson?id='+lesson.id+'"]').click();
    } else {
      await sections.last().getByText('Xem trước',{exact:false}).last().click();
    }
    await page.waitForFunction(()=>document.querySelector('video')?.readyState>=1);
    const duration = await page.locator('video').evaluate(async video=>{
      video.muted=true;
      video.currentTime = video.duration*.62;
      await video.play();
      await new Promise(resolve=>video.requestVideoFrameCallback(resolve));
      video.pause();
      return video.duration;
    });
    assert.equal(Math.floor(duration),lesson.duration);
    await page.screenshot({path:base+'/'+role+'-lesson.png'});
    const pdf = await page.request.get(lesson.document_src,{headers:{Range:'bytes=0-15'}});
    assert.equal(pdf.status(),206);
    assert.equal((await pdf.body()).slice(0,4).toString(),'%PDF');
    assert.deepEqual(errors,[]);
    console.log(role,course.chapter_count,course.lesson_count,course.video_duration,lesson.id,duration,'PDF 206');
  } catch(err) {
    await page.screenshot({path:base+'/'+role+'-error.png'});
    console.log(role, page.url(),errors);
    throw err;
  } finally { await page.close(); }
}
async function checkFiles(browser) {
  const page = await browser.newPage();
  const queue = files.slice();
  const measured = {};
  async function worker(){
    while(queue.length){
      const item=queue.shift();
      const result=await page.evaluate(r=>new Promise(resolve=>{
        const v=document.createElement('video');
        const timeout=setTimeout(()=>done('timeout'),12000);
        function done(value){
          clearTimeout(timeout);
          v.onerror=null;
          v.onseeked=null;
          v.removeAttribute('src');
          v.load();
          resolve(value);
        }
        v.onerror=()=>done('cannot play');
        v.onloadedmetadata=()=>{ v.currentTime=v.duration*.65; };
        v.onseeked=()=>done(v.duration);
        v.src=r.video_src;
      }),item);
      assert(Number.isFinite(result) && Math.abs(result-item.duration)<=1.01,'video '+item.id);
      measured[item.id] = result;
      const pdf=await page.request.get(item.document_src,{headers:{Range:'bytes=0-9'}});
      assert.equal(pdf.status(),206,'PDF '+item.id);
      assert.equal((await pdf.body()).slice(0,4).toString(),'%PDF');
      await pdf.dispose();
    }
  }
  await Promise.all(Array.from({length:3},worker));
  fs.writeFileSync(base+'/chrome-seconds.json',JSON.stringify(measured));
  const discrepancies = files.filter(r=>Math.floor(measured[r.id])!==r.duration).map(r=>[r.id,measured[r.id],r.duration]);
  assert.deepEqual(discrepancies,[]);
  console.log('Chrome seek, duration and PDF range checks',files.length);
  await page.close();
}
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    for (const f of fixtures) await check(browser,f);
    await checkFiles(browser);
  }
  finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
