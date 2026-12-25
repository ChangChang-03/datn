import { useEffect, useState } from 'react';
import { placement, skills, difficulties } from '../../services/placement';

const empty = {skill:'vocabulary', difficulty:'easy', topic:'', prompt:'', choices:['','','',''], source:'', answer:0, explanation:''};
const options = obj => Object.entries(obj).map(([v,label])=><option key={v} value={v}>{label}</option>);

export default function PlacementBank() {
  const [items,setItems] = useState([]);
  const [form,setForm] = useState(empty);
  const [filter,setFilter] = useState({skill:'',difficulty:'',state:'',origin:''});
  const [query,setQuery] = useState('');
  const [busy,setBusy] = useState(false);
  const [message,setMessage] = useState('');
  const update = patch=>setForm(old=>({...old,...patch}));
  const load = async()=>setItems(await placement('/bank'));
  useEffect(()=>{load().catch(e=>setMessage(e.message));},[]);
  const visible = items.filter(q=>Object.entries(filter).every(([k,v])=>!v||q[k]===v) &&
    [q.prompt,q.topic,q.id,q.source].join(' ').toLowerCase().includes(query.trim().toLowerCase()));

  async function save(state, item=form) {
    if (state==='deleted' && !window.confirm('Xóa câu #'+item.id+' khỏi ngân hàng?')) return;
    setBusy(true);
    setMessage('');
    try {
      if (state==='ai') {
        setForm(await placement('/generate',{skill:form.skill,topic:form.topic,difficulty:form.difficulty}));
        setMessage('Đã tạo bản nháp AI. Kiểm tra nội dung và đáp án trước khi duyệt.');
      } else {
        await placement('/bank',{...item,state});
        setForm(empty);
        setMessage('Đã cập nhật ngân hàng câu hỏi.');
      }
      await load();
    } catch(e) { setMessage(e.message); }
    finally { setBusy(false); }
    window.scrollTo(0,0);
  }
  return <div className="pt">
    <small>PLACEMENT TEST</small><h1>Ngân hàng câu hỏi đầu vào</h1>
    {message && <p className="pt-panel" role="status">{message}</p>}
    <div className="pt-grid bank">
      <section className="pt-panel">
        <div className="pt-between"><h2>{form.id ? 'Câu #'+form.id : 'Câu hỏi mới'}</h2>
          <button className="soft" disabled={busy} onClick={()=>{setForm(empty);setMessage('');}}>Tạo mới</button></div>
        <div className="pt-row">
          <select aria-label="Kỹ năng" value={form.skill} onChange={e=>update({skill:e.target.value})}>{options(skills)}</select>
          <select aria-label="Độ khó" value={form.difficulty} onChange={e=>update({difficulty:e.target.value})}>{options(difficulties)}</select>
        </div>
        <label>Chủ đề<input value={form.topic} onChange={e=>update({topic:e.target.value})}/></label>
        <button className="soft" disabled={busy || !form.topic.trim()} onClick={()=>save('ai')}>Tạo bản nháp bằng AI</button>
        {['reading','listening'].includes(form.skill) && <label>{form.skill==='reading'?'Đoạn văn':'Lời đọc tiếng Anh'}
          <textarea rows="5" value={form.source} onChange={e=>update({source:e.target.value})}/></label>}
        <label>Câu hỏi<textarea value={form.prompt} onChange={e=>update({prompt:e.target.value})}/></label>
        {form.choices.map((v,i)=><label key={i}>Phương án {'ABCD'[i]}
          <input value={v} onChange={e=>update({choices:form.choices.map((x,j)=>j===i?e.target.value:x)})}/></label>)}
        <label>Đáp án đúng <select value={form.answer} onChange={e=>update({answer:+e.target.value})}>
          {options(['A','B','C','D'])}</select></label>
        <label>Giải thích<textarea value={form.explanation} onChange={e=>update({explanation:e.target.value})}/></label>
        <div className="pt-row">
          <button disabled={busy} onClick={()=>save('approved')}>Lưu và duyệt</button>
          <button className="soft" disabled={busy} onClick={()=>save('draft')}>Lưu nháp</button>
          {form.id && <button className="soft" disabled={busy} onClick={()=>save('deleted')}>Xóa</button>}
        </div>
      </section>
      <section className="pt-panel">
        <h2>{visible.length} câu hỏi</h2>
        <input type="search" aria-label="Tìm câu hỏi" placeholder="Tìm mã, nội dung, chủ đề…" value={query} onChange={e=>setQuery(e.target.value)}/>
        <div className="pt-row">
          {Object.entries({skill:['Kỹ năng',skills],difficulty:['Độ khó',difficulties],state:['Trạng thái',{draft:'Chờ duyệt',approved:'Đã duyệt'}],origin:['Nguồn',{ai:'AI',teacher:'Giảng viên',seed:'Mẫu'}]}).map(([key,[name,values]])=>
            <select key={key} aria-label={'Lọc '+name} value={filter[key]} onChange={e=>setFilter({...filter,[key]:e.target.value})}>
              <option value="">{name}</option>{options(values)}</select>)}
        </div>
        {visible.map(q=><article key={q.id}>
          <small>#{q.id} · {skills[q.skill]} · {difficulties[q.difficulty]} · {q.origin==='ai'?'AI · ':''}{q.state==='draft'?'Chờ duyệt':'Đã duyệt'}</small>
          <p>{q.prompt}</p>
          <button className="soft" disabled={busy} onClick={()=>{setForm(q);setMessage('');window.scrollTo(0,0);}}>Xem và sửa</button>
        </article>)}
      </section>
    </div>
  </div>;
}
