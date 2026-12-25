import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Radar, Line } from 'react-chartjs-2';
import { Chart as ChartJS, RadialLinearScale, CategoryScale, LinearScale, PointElement, LineElement, Filler, Tooltip, Legend } from 'chart.js';
import { skills } from '../../services/placement';
import useDashboardPlacement from '../../pages/student/LearnerOnboarding';
import { SkillPlan } from './SkillPlan';

ChartJS.register(RadialLinearScale, CategoryScale, LinearScale, PointElement, LineElement, Filler, Tooltip, Legend);
const keys = Object.keys(skills);
const colors = ['#2656cf','#00816d','#b35311','#813dc4'];
const common = { responsive:true, maintainAspectRatio:false, animation:false, plugins:{
  legend:{position:'bottom', labels:{usePointStyle:true, boxWidth:8, padding:14}},
  tooltip:{callbacks:{label: item=>item.dataset.label+' · '+item.raw+'%'}}
}};
const radarOptions = {...common, scales:{r:{min:0,max:100,ticks:{display:false,stepSize:25},pointLabels:{font:{size:12}}}}};
const lineOptions = {...common, scales:{y:{min:0,max:100,ticks:{callback:v=>v+'%'}}, x:{ticks:{maxTicksLimit:6}}}};

export default function SkillProfile() {
  const { result, error, reload } = useDashboardPlacement();
  const [skill,setSkill] = useState('all');
  if (error) return <div role="alert">{error} <button className="s-btn" onClick={reload}>Thử lại</button></div>;
  if (result===undefined) return <p role="status">Đang tải hồ sơ năng lực…</p>;
  const profile = result?.stage?.profile;
  if (!profile) return <Link className="s-btn s-btn-outline" to="/student/placement">Hoàn thành bài đầu vào để theo dõi kỹ năng →</Link>;
  const {initial,current,counts,timeline} = profile;
  const radar = { labels:keys.map(k=>skills[k]), datasets:[
    {label:'Đầu vào',data:keys.map(k=>initial[k]),borderColor:'#77849c',borderDash:[5,4],backgroundColor:'#77849c12'},
    {label:'Hiện tại',data:keys.map(k=>current[k]),borderColor:colors[0],backgroundColor:'#2656cf24'}
  ]};
  const lines = {labels:timeline.map((p,i)=> i ? p.day.split('-').reverse().join('/') : 'Đầu vào'),
    datasets:keys.map((k,i)=>({label:skills[k],data:timeline.map(p=>p.scores[k]),borderColor:colors[i],
      backgroundColor:colors[i],borderWidth:2,pointRadius:3})).filter(d=>skill==='all'||d.label===skills[skill])};
  return <section className="skill-profile" aria-labelledby="skills-title">
    <h2 id="skills-title">Hồ sơ năng lực</h2>
    <p>{profile.course_count ? 'Đã cập nhật từ '+profile.course_count+' khóa học có câu trả lời được phân loại.' :
      'Chưa có câu luyện tập được phân loại. Các chỉ số hiện dùng kết quả đầu vào.'}</p>
    <div className="skill-graphs">
      <div><h3>So sánh bốn kỹ năng</h3>
        <div className="skill-chart"><Radar data={radar} options={radarOptions} aria-label="So sánh kỹ năng đầu vào và hiện tại"/></div>
      </div>
      <div><div className="skill-line-head"><h3>Tiến bộ theo ngày</h3>
        <select value={skill} aria-label="Kỹ năng trên biểu đồ" onChange={e=>setSkill(e.target.value)}>
          <option value="all">Tất cả kỹ năng</option>{keys.map(k=><option key={k} value={k}>{skills[k]}</option>)}
        </select></div>
        {timeline.length>1 ? <div className="skill-chart"><Line data={lines} options={lineOptions} aria-label="Điểm kỹ năng theo ngày"/></div>
          : <p className="skill-empty">Biểu đồ sẽ xuất hiện sau khi bạn làm Quiz có câu hỏi phù hợp.</p>}
      </div>
    </div>
    <div className="skill-scroll"><table><thead><tr><th>Kỹ năng</th><th>Đầu vào</th><th>Hiện tại</th><th>Thay đổi</th><th>Luyện tập đúng</th></tr></thead>
      <tbody>{keys.map(k=>{
        const delta=Number((current[k]-initial[k]).toFixed(1));
        return <tr key={k}><th>{skills[k]}</th><td>{initial[k]}%</td><td><b>{current[k]}%</b></td>
          <td className={delta>0?'skill-up':delta<0?'skill-down':''}>{counts[k] ? (delta>0?'+':'')+delta+' đpt' : '—'}</td>
          <td>{counts[k]?profile.correct[k]+'/'+counts[k]:'Chưa có'}</td></tr>;
      })}</tbody>
    </table></div>
    <details><summary>Cách tính và giới hạn</summary>
      <p>Mỗi kỹ năng tính theo tỷ lệ trả lời đúng trên 10 câu đầu vào và các câu luyện tập từ ngày kiểm tra ở các khóa còn quyền học. Cùng một câu trong một khóa chỉ tính lần trả lời gần nhất. Đpt là điểm phần trăm.</p>
      <p>Ưu tiên chủ đề câu hỏi, sau đó dùng phân loại đề hoặc kỹ năng chính của bài học. Đây là ước tính từ Quiz, tách biệt với điểm xét nâng trình độ. Biểu đồ hiển thị tối đa 30 ngày có kết quả gần nhất.</p>
      <p>Đã bỏ qua {profile.ignored} lượt trả lời chưa xác định được kỹ năng.</p>
    </details>
    <SkillPlan profile={profile}/>
  </section>;
}
