import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Chart as ChartJS, CategoryScale, LinearScale, BarElement, LineElement,
  PointElement, ArcElement, Filler, Tooltip, Legend
} from 'chart.js';
import { Bar, Line, Doughnut } from 'react-chartjs-2';
import { getSummary, getRecords, sendChat } from '../services/api';

ChartJS.register(CategoryScale, LinearScale, BarElement, LineElement, PointElement, ArcElement, Filler, Tooltip, Legend);

const fmt = (n) => '₹' + Math.round(n).toLocaleString('en-IN');
const pct = (n) => (n * 100).toFixed(1) + '%';

export default function DashboardPage() {
  const nav = useNavigate();
  const user = JSON.parse(localStorage.getItem('fincoach_user') || '{}');
  const [summary, setSummary] = useState(null);
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeNav, setActiveNav] = useState('dashboard');
  const [chatOpen, setChatOpen] = useState(true);
  const [messages, setMessages] = useState([
    { role:'assistant', content:"Hi! I'm your AI Finance Coach 🎯 I've analyzed your financial data. Ask me anything about your spending, savings, investments, or how to improve your financial health!" }
  ]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const chatEndRef = useRef(null);

  useEffect(() => {
    async function load() {
      try {
        const [sumRes, recRes] = await Promise.all([getSummary(), getRecords()]);
        setSummary(sumRes.data);
        setRecords(recRes.data);
      } catch(e) {
        if(e?.response?.status === 401) { localStorage.clear(); nav('/login'); }
      } finally { setLoading(false); }
    }
    load();
  }, []);

  useEffect(() => { chatEndRef.current?.scrollIntoView({behavior:'smooth'}); }, [messages]);

  const sendMessage = async () => {
    if (!chatInput.trim() || chatLoading) return;
    const userMsg = { role: 'user', content: chatInput.trim() };
    const newMsgs = [...messages, userMsg];
    setMessages(newMsgs); setChatInput(''); setChatLoading(true);
    try {
      const res = await sendChat(newMsgs.map(m => ({ role: m.role, content: m.content })));
      setMessages(prev => [...prev, { role:'assistant', content: res.data.reply }]);
    } catch {
      setMessages(prev => [...prev, { role:'assistant', content:"Sorry, I'm having trouble connecting. Please check your API key configuration." }]);
    } finally { setChatLoading(false); }
  };

  const logout = () => { localStorage.clear(); nav('/login'); };

  // Prepare chart data from records
  const monthlyData = React.useMemo(() => {
    if (!records.length) return null;
    const sorted = [...records].sort((a,b) => new Date(a.date)-new Date(b.date)).slice(-12);
    return {
      labels: sorted.map(r => {
        const d = new Date(r.date);
        return d.toLocaleDateString('en-IN',{month:'short',year:'2-digit'});
      }),
      income: sorted.map(r => r.monthly_income),
      expense: sorted.map(r => r.monthly_expense_total),
      savings: sorted.map(r => r.actual_savings),
    };
  }, [records]);

  const categoryData = React.useMemo(() => {
    if (!summary?.top_categories) return null;
    const colors = ['#6366f1','#10b981','#f59e0b','#ef4444','#06b6d4','#8b5cf6'];
    return {
      labels: summary.top_categories.map(c=>c.category),
      datasets: [{ data: summary.top_categories.map(c=>c.count), backgroundColor: colors, borderWidth: 0, hoverOffset: 8 }]
    };
  }, [summary]);

  const cashflowChartData = monthlyData ? {
    labels: monthlyData.labels,
    datasets: [
      { label:'Income', data: monthlyData.income, backgroundColor:'rgba(99,102,241,0.8)', borderRadius:6 },
      { label:'Expense', data: monthlyData.expense, backgroundColor:'rgba(239,68,68,0.7)', borderRadius:6 },
    ]
  } : null;

  const savingsChartData = monthlyData ? {
    labels: monthlyData.labels,
    datasets: [{
      label:'Savings',
      data: monthlyData.savings,
      borderColor:'#10b981',
      backgroundColor:'rgba(16,185,129,0.08)',
      fill:true,
      tension:0.4,
      pointBackgroundColor:'#10b981',
      pointRadius:4,
    }]
  } : null;

  const chartOpts = (yPrefix='₹') => ({
    responsive: true, maintainAspectRatio: false,
    plugins: { legend:{display:false}, tooltip:{ backgroundColor:'#1a2540', titleColor:'#94a3b8', bodyColor:'#e2e8f0', borderColor:'rgba(99,179,237,0.2)', borderWidth:1, callbacks:{ label: ctx => `${yPrefix}${Math.round(ctx.raw).toLocaleString('en-IN')}` } } },
    scales: {
      x: { grid:{color:'rgba(255,255,255,0.04)'}, ticks:{color:'#64748b',font:{size:11}} },
      y: { grid:{color:'rgba(255,255,255,0.04)'}, ticks:{color:'#64748b',font:{size:11}, callback: v=>`₹${(v/1000).toFixed(0)}k`} },
    }
  });

  const donutOpts = {
    responsive:true, maintainAspectRatio:false, cutout:'70%',
    plugins:{ legend:{display:false}, tooltip:{ backgroundColor:'#1a2540', bodyColor:'#e2e8f0', borderColor:'rgba(99,179,237,0.2)', borderWidth:1 } }
  };

  const adviceScore = summary?.advice_score || 0;
  const getScoreColor = (s) => s >= 70 ? '#10b981' : s >= 40 ? '#f59e0b' : '#ef4444';
  const getScoreLabel = (s) => s >= 70 ? 'Excellent' : s >= 40 ? 'Good' : 'Needs Work';

  if (loading) return (
    <div style={{height:'100vh',display:'flex',alignItems:'center',justifyContent:'center',background:'#0a0e1a',flexDirection:'column',gap:16}}>
      <div style={{width:48,height:48,border:'3px solid rgba(99,102,241,0.3)',borderTop:'3px solid #6366f1',borderRadius:'50%',animation:'spin 0.8s linear infinite'}} />
      <style>{`@keyframes spin{to{transform:rotate(360deg)}}`}</style>
      <p style={{color:'#64748b',fontSize:14}}>Loading your financial data...</p>
    </div>
  );

  const noData = !summary;

  return (
    <div style={s.root}>
      {/* Sidebar */}
      <aside style={s.sidebar}>
        <div style={s.sidebarLogo}>
          <div style={s.logoIcon}>₹</div>
          <div>
            <div style={s.logoText}><span style={{color:'#6366f1'}}>Fin</span><span style={{color:'white'}}>Coach</span></div>
            <div style={{fontSize:10,color:'#10b981',letterSpacing:1}}>AI POWERED</div>
          </div>
        </div>

        <nav style={s.nav}>
          {[
            {id:'dashboard',icon:'⊞',label:'Dashboard'},
            {id:'analytics',icon:'📈',label:'Analytics'},
            {id:'records',icon:'📋',label:'Records'},
            {id:'budget',icon:'🎯',label:'Budget'},
            {id:'insights',icon:'💡',label:'Insights'},
          ].map(item => (
            <button key={item.id} onClick={()=>setActiveNav(item.id)} style={{...s.navItem, ...(activeNav===item.id?s.navActive:{})}}>
              <span style={{fontSize:16}}>{item.icon}</span>
              <span>{item.label}</span>
              {activeNav===item.id && <div style={s.navDot}/>}
            </button>
          ))}
        </nav>

        <div style={s.sidebarBottom}>
          <div style={s.userCard}>
            <div style={s.avatar}>{(user.full_name||user.email||'U')[0].toUpperCase()}</div>
            <div style={{flex:1,minWidth:0}}>
              <div style={{fontSize:13,fontWeight:600,color:'white',overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap'}}>{user.full_name || 'User'}</div>
              <div style={{fontSize:11,color:'#64748b',overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap'}}>{user.email}</div>
            </div>
            <button onClick={logout} style={{background:'none',border:'none',color:'#64748b',cursor:'pointer',fontSize:16}} title="Logout">⏻</button>
          </div>
        </div>
      </aside>

      {/* Main */}
      <main style={s.main}>
        {/* Header */}
        <header style={s.header}>
          <div>
            <h1 style={s.headerTitle}>
              {activeNav==='dashboard'?'Dashboard':activeNav==='analytics'?'Analytics':activeNav==='records'?'Records':activeNav==='budget'?'Budget Planner':'Insights'}
            </h1>
            <p style={s.headerSub}>{new Date().toLocaleDateString('en-IN',{weekday:'long',year:'numeric',month:'long',day:'numeric'})}</p>
          </div>
          <div style={{display:'flex',gap:12,alignItems:'center'}}>
            {noData && <div style={s.noBadge}>No data — run seed_data.py</div>}
            <button onClick={()=>setChatOpen(o=>!o)} style={s.chatToggle}>
              {chatOpen?'✕ Close Chat':'💬 AI Coach'}
            </button>
          </div>
        </header>

        <div style={s.content}>
          {activeNav==='dashboard' && (
            <>
              {/* KPI Cards */}
              <div style={s.kpiGrid}>
                <KPICard label="Avg Monthly Income" value={summary?fmt(summary.avg_income):'₹—'} sub={summary?`${Math.round(summary.positive_cash_flow_pct)}% positive flow`:''} color="#6366f1" icon="💰" />
                <KPICard label="Avg Monthly Expense" value={summary?fmt(summary.avg_expense):'₹—'} sub={summary?`Discretionary: ${fmt(summary.avg_discretionary)}`:''} color="#ef4444" icon="💸" />
                <KPICard label="Avg Savings Rate" value={summary?pct(summary.avg_savings_rate):'—%'} sub={summary?`Goals met: ${summary.goal_met_count}x`:''} color="#10b981" icon="📊" />
                <KPICard label="Credit Score" value={summary?Math.round(summary.avg_credit_score):'—'} sub={summary?`Debt ratio: ${pct(summary.avg_debt_ratio)}`:''} color="#f59e0b" icon="⭐" />
                <KPICard label="Avg Investment" value={summary?fmt(summary.avg_investment):'₹—'} sub="Monthly allocation" color="#06b6d4" icon="📈" />
                <KPICard label="Finance Score" value={summary?`${adviceScore.toFixed(0)}/100`:'—'} sub={summary?getScoreLabel(adviceScore):''} color={getScoreColor(adviceScore)} icon="🏆" />
              </div>

              {/* Charts Row 1 */}
              <div style={s.row2}>
                <div style={s.chartCard}>
                  <div style={s.chartHeader}>
                    <h3 style={s.chartTitle}>Monthly Cash Flow</h3>
                    <span style={s.badge}>Last 12 months</span>
                  </div>
                  <div style={{height:220}}>
                    {cashflowChartData ? <Bar data={cashflowChartData} options={chartOpts()} /> : <NoData/>}
                  </div>
                  <div style={{display:'flex',gap:16,marginTop:12}}>
                    <LegendDot color="#6366f1" label="Income"/>
                    <LegendDot color="#ef4444" label="Expense"/>
                  </div>
                </div>

                <div style={s.chartCardSm}>
                  <div style={s.chartHeader}>
                    <h3 style={s.chartTitle}>Spending Categories</h3>
                    <span style={s.badge}>Top 6</span>
                  </div>
                  <div style={{height:180,position:'relative'}}>
                    {categoryData ? <Doughnut data={categoryData} options={donutOpts}/> : <NoData/>}
                  </div>
                  {summary?.top_categories && (
                    <div style={{display:'flex',flexWrap:'wrap',gap:6,marginTop:12}}>
                      {summary.top_categories.map((c,i)=>(
                        <span key={i} style={{...s.catTag, background:['rgba(99,102,241,0.15)','rgba(16,185,129,0.15)','rgba(245,158,11,0.15)','rgba(239,68,68,0.15)','rgba(6,182,212,0.15)','rgba(139,92,246,0.15)'][i]}}>
                          {c.category} ({c.count})
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Charts Row 2 */}
              <div style={s.row3}>
                <div style={s.chartCard}>
                  <div style={s.chartHeader}>
                    <h3 style={s.chartTitle}>Savings Trend</h3>
                    <span style={s.badge}>Rolling 12mo</span>
                  </div>
                  <div style={{height:200}}>
                    {savingsChartData ? <Line data={savingsChartData} options={chartOpts()}/> : <NoData/>}
                  </div>
                </div>

                <div style={{...s.chartCardSm,display:'flex',flexDirection:'column',gap:16}}>
                  <h3 style={s.chartTitle}>Financial Health</h3>
                  <HealthBar label="Emergency Fund Coverage" value={summary?Math.min((summary.avg_emergency_fund/(summary.avg_expense*3))*100,100):0} color="#10b981"/>
                  <HealthBar label="Savings Goal Achievement" value={summary?summary.avg_savings_rate*100:0} color="#6366f1"/>
                  <HealthBar label="Investment Rate" value={summary?Math.min((summary.avg_investment/summary.avg_income)*100,100):0} color="#06b6d4"/>
                  <HealthBar label="Debt Load" value={summary?(100-summary.avg_debt_ratio*100):100} color="#f59e0b" inverted/>
                  <HealthBar label="Finance Score" value={adviceScore} color={getScoreColor(adviceScore)}/>
                </div>
              </div>

              {/* Alerts */}
              {summary && (
                <div style={s.alertsCard}>
                  <div style={s.chartHeader}>
                    <h3 style={s.chartTitle}>Financial Alerts</h3>
                    <span style={s.badgeRed}>{getAlerts(summary).length} active</span>
                  </div>
                  <div style={{display:'flex',flexDirection:'column',gap:8}}>
                    {getAlerts(summary).map((a,i)=>(
                      <div key={i} style={{...s.alert, borderLeft:`3px solid ${a.color}`}}>
                        <span style={{fontSize:16}}>{a.icon}</span>
                        <span style={{fontSize:13,color:'#e2e8f0'}}>{a.msg}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}

          {activeNav==='records' && (
            <RecordsTable records={records}/>
          )}

          {activeNav==='analytics' && (
            <AnalyticsView records={records} summary={summary} chartOpts={chartOpts}/>
          )}

          {activeNav==='budget' && (
            <BudgetView summary={summary}/>
          )}

          {activeNav==='insights' && (
            <InsightsView summary={summary} records={records}/>
          )}
        </div>
      </main>

      {/* AI Chat Panel */}
      {chatOpen && (
        <aside style={s.chatPanel}>
          <div style={s.chatHeader}>
            <div style={{display:'flex',alignItems:'center',gap:10}}>
              <div style={s.chatAvatar}>🤖</div>
              <div>
                <div style={{fontWeight:600,fontSize:14,color:'white'}}>FinCoach AI</div>
                <div style={{fontSize:11,color:'#10b981'}}>● Online & Ready</div>
              </div>
            </div>
            <div style={{display:'flex',gap:8}}>
              {['Save','Invest','Health'].map(q=>(
                <button key={q} onClick={()=>{setChatInput(`How can I improve my ${q.toLowerCase()}?`);}} style={s.quickBtn}>{q}</button>
              ))}
            </div>
          </div>

          <div style={s.chatMessages}>
            {messages.map((m,i)=>(
              <div key={i} style={{display:'flex',justifyContent:m.role==='user'?'flex-end':'flex-start',marginBottom:12}}>
                <div style={m.role==='user'?s.userBubble:s.aiBubble}>
                  {m.content}
                </div>
              </div>
            ))}
            {chatLoading && (
              <div style={{display:'flex',justifyContent:'flex-start',marginBottom:12}}>
                <div style={s.aiBubble}><span style={{animation:'blink 1s infinite'}}>● ● ●</span></div>
              </div>
            )}
            <div ref={chatEndRef}/>
          </div>

          <div style={s.chatInputArea}>
            <div style={{display:'flex',gap:8}}>
              {['Spending tips','Budget advice','Investment ideas'].map(q=>(
                <button key={q} onClick={()=>setChatInput(q)} style={s.quickChip}>{q}</button>
              ))}
            </div>
            <div style={{display:'flex',gap:8,marginTop:8}}>
              <input
                value={chatInput}
                onChange={e=>setChatInput(e.target.value)}
                onKeyDown={e=>e.key==='Enter'&&sendMessage()}
                placeholder="Ask about your finances..."
                style={{flex:1,fontSize:13,padding:'10px 14px'}}
              />
              <button onClick={sendMessage} disabled={chatLoading} style={s.sendBtn}>→</button>
            </div>
          </div>
        </aside>
      )}

      <style>{`
        @keyframes blink{0%,100%{opacity:0.3}50%{opacity:1}}
        @keyframes fadeIn{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
      `}</style>
    </div>
  );
}

function KPICard({label,value,sub,color,icon}) {
  return (
    <div style={{...s.kpiCard, borderTop:`2px solid ${color}`}}>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'flex-start',marginBottom:12}}>
        <span style={{fontSize:11,color:'#64748b',textTransform:'uppercase',letterSpacing:0.8,fontWeight:600}}>{label}</span>
        <span style={{fontSize:20}}>{icon}</span>
      </div>
      <div style={{fontSize:28,fontWeight:800,color:'white',letterSpacing:-1,marginBottom:4}}>{value}</div>
      <div style={{fontSize:12,color:'#64748b'}}>{sub}</div>
    </div>
  );
}

function HealthBar({label,value,color}) {
  return (
    <div>
      <div style={{display:'flex',justifyContent:'space-between',marginBottom:6}}>
        <span style={{fontSize:12,color:'#94a3b8'}}>{label}</span>
        <span style={{fontSize:12,color:'white',fontWeight:600}}>{Math.round(value)}%</span>
      </div>
      <div style={{height:6,background:'rgba(255,255,255,0.06)',borderRadius:4,overflow:'hidden'}}>
        <div style={{height:'100%',width:`${Math.min(value,100)}%`,background:color,borderRadius:4,transition:'width 1s ease'}}/>
      </div>
    </div>
  );
}

function LegendDot({color,label}) {
  return <div style={{display:'flex',alignItems:'center',gap:6}}><div style={{width:10,height:10,borderRadius:2,background:color}}/><span style={{fontSize:12,color:'#64748b'}}>{label}</span></div>;
}

function NoData() {
  return <div style={{height:'100%',display:'flex',alignItems:'center',justifyContent:'center',color:'#64748b',fontSize:13}}>No data — seed your database first</div>;
}

function getAlerts(s) {
  const alerts = [];
  if (s.avg_credit_score < 700) alerts.push({icon:'⚠️',msg:`Credit score ${Math.round(s.avg_credit_score)} — keep above 750 for best loan rates.`,color:'#f59e0b'});
  if (s.avg_savings_rate < 0.2) alerts.push({icon:'📉',msg:`Savings rate ${pct(s.avg_savings_rate)} — aim for at least 20%.`,color:'#ef4444'});
  if (s.avg_debt_ratio > 0.4) alerts.push({icon:'💳',msg:`Debt-to-income ratio ${pct(s.avg_debt_ratio)} — high, consider debt reduction.`,color:'#ef4444'});
  if (s.avg_emergency_fund < s.avg_expense * 3) alerts.push({icon:'🏦',msg:`Emergency fund covers < 3 months expenses. Build it up!`,color:'#f59e0b'});
  if (s.avg_investment < s.avg_income * 0.1) alerts.push({icon:'📊',msg:`Investing only ${pct(s.avg_investment/s.avg_income)} of income. Target 10–15%.`,color:'#06b6d4'});
  if (alerts.length === 0) alerts.push({icon:'✅',msg:`Great financial health! Keep maintaining your current habits.`,color:'#10b981'});
  return alerts;
}

function RecordsTable({records}) {
  const [page, setPage] = useState(0);
  const PAGE_SIZE = 20;
  const sorted = [...records].sort((a,b)=>new Date(b.date)-new Date(a.date));
  const paged = sorted.slice(page*PAGE_SIZE,(page+1)*PAGE_SIZE);
  const pages = Math.ceil(records.length/PAGE_SIZE);
  return (
    <div style={{...s.chartCard,overflow:'hidden'}}>
      <div style={s.chartHeader}>
        <h3 style={s.chartTitle}>Financial Records ({records.length} total)</h3>
      </div>
      <div style={{overflowX:'auto'}}>
        <table style={{width:'100%',borderCollapse:'collapse',fontSize:13}}>
          <thead><tr style={{borderBottom:'1px solid rgba(99,179,237,0.1)'}}>
            {['Date','Income','Expense','Savings Rate','Category','Cash Flow','Credit','Stress'].map(h=>(
              <th key={h} style={{padding:'10px 12px',textAlign:'left',color:'#64748b',fontWeight:600,whiteSpace:'nowrap'}}>{h}</th>
            ))}
          </tr></thead>
          <tbody>
            {paged.map((r,i)=>(
              <tr key={r.id} style={{borderBottom:'1px solid rgba(99,179,237,0.05)',background:i%2?'rgba(255,255,255,0.01)':'transparent'}}>
                <td style={{padding:'10px 12px',color:'#94a3b8'}}>{r.date}</td>
                <td style={{padding:'10px 12px',color:'#10b981'}}>₹{Math.round(r.monthly_income).toLocaleString('en-IN')}</td>
                <td style={{padding:'10px 12px',color:'#ef4444'}}>₹{Math.round(r.monthly_expense_total).toLocaleString('en-IN')}</td>
                <td style={{padding:'10px 12px',color:'#6366f1'}}>{(r.savings_rate*100).toFixed(1)}%</td>
                <td style={{padding:'10px 12px',color:'#e2e8f0'}}>{r.category}</td>
                <td style={{padding:'10px 12px'}}>
                  <span style={{padding:'2px 10px',borderRadius:20,fontSize:11,fontWeight:600,background:r.cash_flow_status==='Positive'?'rgba(16,185,129,0.15)':r.cash_flow_status==='Negative'?'rgba(239,68,68,0.15)':'rgba(245,158,11,0.15)',color:r.cash_flow_status==='Positive'?'#10b981':r.cash_flow_status==='Negative'?'#ef4444':'#f59e0b'}}>{r.cash_flow_status}</span>
                </td>
                <td style={{padding:'10px 12px',color:'#e2e8f0'}}>{r.credit_score}</td>
                <td style={{padding:'10px 12px'}}>
                  <span style={{padding:'2px 10px',borderRadius:20,fontSize:11,fontWeight:600,background:r.financial_stress_level==='Low'?'rgba(16,185,129,0.15)':r.financial_stress_level==='High'?'rgba(239,68,68,0.15)':'rgba(245,158,11,0.15)',color:r.financial_stress_level==='Low'?'#10b981':r.financial_stress_level==='High'?'#ef4444':'#f59e0b'}}>{r.financial_stress_level}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {pages > 1 && (
        <div style={{display:'flex',gap:8,padding:'12px 0',justifyContent:'center'}}>
          <button className="btn-ghost" disabled={page===0} onClick={()=>setPage(p=>p-1)} style={{padding:'6px 14px',fontSize:12}}>← Prev</button>
          <span style={{color:'#64748b',fontSize:13,lineHeight:'32px'}}>Page {page+1} of {pages}</span>
          <button className="btn-ghost" disabled={page===pages-1} onClick={()=>setPage(p=>p+1)} style={{padding:'6px 14px',fontSize:12}}>Next →</button>
        </div>
      )}
    </div>
  );
}

function AnalyticsView({records, summary, chartOpts}) {
  const incomeTypes = React.useMemo(()=>{
    if(!records.length) return null;
    const counts = {};
    records.forEach(r=>{counts[r.income_type]=(counts[r.income_type]||0)+1});
    return { labels:Object.keys(counts), datasets:[{data:Object.values(counts),backgroundColor:['#6366f1','#10b981','#f59e0b'],borderWidth:0,hoverOffset:6}] };
  },[records]);

  const scenarioData = React.useMemo(()=>{
    if(!records.length) return null;
    const sc = {};
    records.forEach(r=>{if(!sc[r.financial_scenario])sc[r.financial_scenario]={income:0,expense:0,n:0};sc[r.financial_scenario].income+=r.monthly_income;sc[r.financial_scenario].expense+=r.monthly_expense_total;sc[r.financial_scenario].n++;});
    const labels=Object.keys(sc);
    return {labels,datasets:[
      {label:'Avg Income',data:labels.map(l=>sc[l].income/sc[l].n),backgroundColor:'rgba(99,102,241,0.8)',borderRadius:6},
      {label:'Avg Expense',data:labels.map(l=>sc[l].expense/sc[l].n),backgroundColor:'rgba(239,68,68,0.7)',borderRadius:6},
    ]};
  },[records]);

  return (
    <div style={{display:'flex',flexDirection:'column',gap:20}}>
      <div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:20}}>
        <div style={s.chartCard}>
          <h3 style={{...s.chartTitle,marginBottom:16}}>Income Type Distribution</h3>
          <div style={{height:220}}>{incomeTypes?<Doughnut data={incomeTypes} options={{...{responsive:true,maintainAspectRatio:false,cutout:'65%',plugins:{legend:{position:'bottom',labels:{color:'#94a3b8',padding:12,font:{size:12}}},tooltip:{backgroundColor:'#1a2540',bodyColor:'#e2e8f0',borderColor:'rgba(99,179,237,0.2)',borderWidth:1}}}}}/> : <NoData/>}</div>
        </div>
        <div style={s.chartCard}>
          <h3 style={{...s.chartTitle,marginBottom:16}}>Income vs Expense by Scenario</h3>
          <div style={{height:220}}>{scenarioData?<Bar data={scenarioData} options={{...chartOpts(),plugins:{...chartOpts().plugins,legend:{display:true,labels:{color:'#94a3b8',padding:12,font:{size:12}}}}}}/> : <NoData/>}</div>
        </div>
      </div>
      {summary && (
        <div style={{display:'grid',gridTemplateColumns:'repeat(4,1fr)',gap:16}}>
          {[
            {label:'Total Records',value:summary.total_records,icon:'📁',color:'#6366f1'},
            {label:'High Stress %',value:`${summary.high_stress_pct.toFixed(0)}%`,icon:'😓',color:'#ef4444'},
            {label:'Avg Emergency Fund',value:fmt(summary.avg_emergency_fund),icon:'🏦',color:'#10b981'},
            {label:'Advice Score',value:`${summary.advice_score.toFixed(0)}/100`,icon:'🎯',color:'#f59e0b'},
          ].map((k,i)=><KPICard key={i} {...k} sub=""/>)}
        </div>
      )}
    </div>
  );
}

function BudgetView({summary}) {
  if(!summary) return <div style={s.chartCard}><NoData/></div>;
  const income = summary.avg_income;
  const categories = [
    {label:'Essential Spending',recommended:50,actual:Math.round((summary.avg_expense-summary.avg_discretionary)/income*100),color:'#6366f1'},
    {label:'Discretionary',recommended:20,actual:Math.round(summary.avg_discretionary/income*100),color:'#f59e0b'},
    {label:'Savings & Investments',recommended:20,actual:Math.round((summary.avg_savings_rate*100+summary.avg_investment/income*100)),color:'#10b981'},
    {label:'Emergency Fund',recommended:5,actual:Math.round(summary.avg_emergency_fund/income*100),color:'#06b6d4'},
    {label:'Debt Payments',recommended:5,actual:Math.round(summary.avg_debt_ratio*100),color:'#ef4444'},
  ];
  return (
    <div style={{display:'flex',flexDirection:'column',gap:20}}>
      <div style={s.chartCard}>
        <div style={s.chartHeader}><h3 style={s.chartTitle}>50/20/20/10 Budget Analysis</h3><span style={s.badge}>vs Recommended</span></div>
        <div style={{display:'flex',flexDirection:'column',gap:20,marginTop:8}}>
          {categories.map((c,i)=>(
            <div key={i}>
              <div style={{display:'flex',justifyContent:'space-between',marginBottom:6}}>
                <span style={{fontSize:13,color:'#e2e8f0'}}>{c.label}</span>
                <div style={{display:'flex',gap:16}}>
                  <span style={{fontSize:12,color:'#64748b'}}>Recommended: {c.recommended}%</span>
                  <span style={{fontSize:12,fontWeight:700,color:Math.abs(c.actual-c.recommended)>10?'#ef4444':'#10b981'}}>{c.actual}% actual</span>
                </div>
              </div>
              <div style={{position:'relative',height:10,background:'rgba(255,255,255,0.05)',borderRadius:6,overflow:'hidden'}}>
                <div style={{position:'absolute',height:'100%',width:`${Math.min(c.recommended,100)}%`,background:'rgba(255,255,255,0.08)',borderRadius:6}}/>
                <div style={{position:'absolute',height:'100%',width:`${Math.min(c.actual,100)}%`,background:c.color,borderRadius:6,transition:'width 1s'}}/>
              </div>
            </div>
          ))}
        </div>
      </div>
      <div style={{display:'grid',gridTemplateColumns:'1fr 1fr 1fr',gap:16}}>
        <div style={s.chartCard}>
          <h3 style={{...s.chartTitle,marginBottom:12}}>Monthly Budget Summary</h3>
          {[
            {k:'Avg Income',v:fmt(summary.avg_income),c:'#10b981'},
            {k:'Avg Expense',v:fmt(summary.avg_expense),c:'#ef4444'},
            {k:'Net Flow',v:fmt(summary.avg_income-summary.avg_expense),c:summary.avg_income>summary.avg_expense?'#10b981':'#ef4444'},
          ].map((r,i)=>(
            <div key={i} style={{display:'flex',justifyContent:'space-between',padding:'10px 0',borderBottom:'1px solid rgba(99,179,237,0.05)'}}>
              <span style={{fontSize:13,color:'#94a3b8'}}>{r.k}</span>
              <span style={{fontSize:13,fontWeight:700,color:r.c}}>{r.v}</span>
            </div>
          ))}
        </div>
        <div style={s.chartCard}>
          <h3 style={{...s.chartTitle,marginBottom:12}}>Savings Analysis</h3>
          {[
            {k:'Savings Rate',v:pct(summary.avg_savings_rate),c:'#6366f1'},
            {k:'Goals Met',v:`${summary.goal_met_count} of ${summary.total_records}`,c:'#10b981'},
            {k:'Avg Savings Amt',v:fmt(summary.avg_income*summary.avg_savings_rate),c:'#06b6d4'},
          ].map((r,i)=>(
            <div key={i} style={{display:'flex',justifyContent:'space-between',padding:'10px 0',borderBottom:'1px solid rgba(99,179,237,0.05)'}}>
              <span style={{fontSize:13,color:'#94a3b8'}}>{r.k}</span>
              <span style={{fontSize:13,fontWeight:700,color:r.c}}>{r.v}</span>
            </div>
          ))}
        </div>
        <div style={s.chartCard}>
          <h3 style={{...s.chartTitle,marginBottom:12}}>Investment Health</h3>
          {[
            {k:'Avg Investment',v:fmt(summary.avg_investment),c:'#f59e0b'},
            {k:'Investment Rate',v:pct(summary.avg_investment/summary.avg_income),c:'#6366f1'},
            {k:'Emergency Fund',v:fmt(summary.avg_emergency_fund),c:'#10b981'},
          ].map((r,i)=>(
            <div key={i} style={{display:'flex',justifyContent:'space-between',padding:'10px 0',borderBottom:'1px solid rgba(99,179,237,0.05)'}}>
              <span style={{fontSize:13,color:'#94a3b8'}}>{r.k}</span>
              <span style={{fontSize:13,fontWeight:700,color:r.c}}>{r.v}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function InsightsView({summary, records}) {
  const tips = summary ? [
    summary.avg_credit_score < 700 && { icon:'💳', title:'Improve Credit Score', desc:`Your avg credit score is ${Math.round(summary.avg_credit_score)}. Pay bills on time, reduce credit utilization below 30%, and avoid new hard inquiries.`, color:'#f59e0b' },
    summary.avg_savings_rate < 0.2 && { icon:'💰', title:'Boost Savings Rate', desc:`You're saving ${pct(summary.avg_savings_rate)}. Set up auto-transfers on payday. Try the 50/30/20 rule — 20% to savings first.`, color:'#10b981' },
    summary.avg_emergency_fund < summary.avg_expense * 3 && { icon:'🏦', title:'Build Emergency Fund', desc:`Emergency fund covers < 3 months. Aim for 6 months (₹${Math.round(summary.avg_expense*6).toLocaleString('en-IN')}). Start small — ₹5,000/month.`, color:'#06b6d4' },
    summary.avg_debt_ratio > 0.35 && { icon:'📉', title:'Reduce Debt Load', desc:`Debt ratio ${pct(summary.avg_debt_ratio)} is high. Use debt avalanche method — attack highest-interest debt first while paying minimums elsewhere.`, color:'#ef4444' },
    summary.avg_investment < summary.avg_income * 0.1 && { icon:'📈', title:'Invest More', desc:`You're investing only ${pct(summary.avg_investment/summary.avg_income)} of income. Consider mutual funds, SIPs, or index funds. Start with ₹${Math.round(summary.avg_income*0.1).toLocaleString('en-IN')}/month.`, color:'#8b5cf6' },
    { icon:'🎯', title:'Track Monthly Budgets', desc:`Set category budgets in advance. Your top expense categories are ${summary.top_categories.slice(0,3).map(c=>c.category).join(', ')}. Track weekly to avoid overruns.`, color:'#6366f1' },
  ].filter(Boolean) : [];

  return (
    <div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:20}}>
      {tips.length===0 && <div style={{...s.chartCard,gridColumn:'1/-1'}}><NoData/></div>}
      {tips.map((t,i)=>(
        <div key={i} style={{...s.chartCard,borderLeft:`3px solid ${t.color}`}}>
          <div style={{display:'flex',gap:12,alignItems:'flex-start'}}>
            <span style={{fontSize:28}}>{t.icon}</span>
            <div>
              <h3 style={{fontSize:15,fontWeight:700,color:'white',marginBottom:6}}>{t.title}</h3>
              <p style={{fontSize:13,color:'#94a3b8',lineHeight:1.7}}>{t.desc}</p>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

const s = {
  root: { display:'flex', height:'100vh', overflow:'hidden', background:'#0a0e1a' },
  sidebar: { width:220, minWidth:220, background:'#0d1424', borderRight:'1px solid rgba(99,179,237,0.08)', display:'flex', flexDirection:'column', padding:'24px 0' },
  sidebarLogo: { display:'flex', alignItems:'center', gap:12, padding:'0 20px', marginBottom:32 },
  logoIcon: { width:40, height:40, borderRadius:10, background:'linear-gradient(135deg,#6366f1,#8b5cf6)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:18, color:'white', fontWeight:700 },
  logoText: { fontSize:18, fontWeight:700, fontFamily:"'Space Grotesk',sans-serif" },
  nav: { display:'flex', flexDirection:'column', gap:2, padding:'0 12px', flex:1 },
  navItem: { display:'flex', alignItems:'center', gap:12, padding:'10px 12px', borderRadius:10, color:'#64748b', background:'transparent', border:'none', cursor:'pointer', fontSize:14, fontWeight:500, position:'relative', textAlign:'left', transition:'all 0.2s' },
  navActive: { background:'rgba(99,102,241,0.12)', color:'white' },
  navDot: { position:'absolute', right:12, width:6, height:6, borderRadius:'50%', background:'#6366f1' },
  sidebarBottom: { padding:'0 12px' },
  userCard: { display:'flex', alignItems:'center', gap:10, padding:'12px', background:'rgba(255,255,255,0.04)', borderRadius:12, border:'1px solid rgba(99,179,237,0.08)' },
  avatar: { width:32, height:32, borderRadius:'50%', background:'linear-gradient(135deg,#6366f1,#8b5cf6)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:14, color:'white', fontWeight:700, flexShrink:0 },
  main: { flex:1, display:'flex', flexDirection:'column', overflow:'hidden' },
  header: { padding:'20px 28px', borderBottom:'1px solid rgba(99,179,237,0.08)', display:'flex', justifyContent:'space-between', alignItems:'center', background:'rgba(13,20,36,0.8)', backdropFilter:'blur(10px)' },
  headerTitle: { fontSize:22, fontWeight:700, color:'white', fontFamily:"'Space Grotesk',sans-serif" },
  headerSub: { fontSize:12, color:'#64748b', marginTop:2 },
  content: { flex:1, overflowY:'auto', padding:'24px 28px', display:'flex', flexDirection:'column', gap:20 },
  kpiGrid: { display:'grid', gridTemplateColumns:'repeat(3,1fr)', gap:16 },
  kpiCard: { background:'#141d35', border:'1px solid rgba(99,179,237,0.1)', borderRadius:16, padding:'20px', position:'relative', overflow:'hidden' },
  row2: { display:'grid', gridTemplateColumns:'1.5fr 1fr', gap:20 },
  row3: { display:'grid', gridTemplateColumns:'1.5fr 1fr', gap:20 },
  chartCard: { background:'#141d35', border:'1px solid rgba(99,179,237,0.1)', borderRadius:16, padding:'20px' },
  chartCardSm: { background:'#141d35', border:'1px solid rgba(99,179,237,0.1)', borderRadius:16, padding:'20px' },
  chartHeader: { display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:16 },
  chartTitle: { fontSize:15, fontWeight:700, color:'white' },
  badge: { padding:'4px 10px', borderRadius:20, background:'rgba(99,102,241,0.15)', color:'#818cf8', fontSize:11, fontWeight:600 },
  badgeRed: { padding:'4px 10px', borderRadius:20, background:'rgba(239,68,68,0.15)', color:'#fca5a5', fontSize:11, fontWeight:600 },
  catTag: { padding:'4px 10px', borderRadius:20, fontSize:11, color:'#e2e8f0', fontWeight:500 },
  alertsCard: { background:'#141d35', border:'1px solid rgba(99,179,237,0.1)', borderRadius:16, padding:'20px' },
  alert: { display:'flex', alignItems:'center', gap:12, padding:'12px 16px', background:'rgba(255,255,255,0.03)', borderRadius:10 },
  noBadge: { background:'rgba(245,158,11,0.15)', color:'#fbbf24', padding:'6px 12px', borderRadius:20, fontSize:12, fontWeight:600 },
  chatToggle: { background:'linear-gradient(135deg,#6366f1,#8b5cf6)', color:'white', padding:'8px 18px', borderRadius:20, fontSize:13, fontWeight:600, border:'none', cursor:'pointer', boxShadow:'0 4px 15px rgba(99,102,241,0.3)' },
  chatPanel: { width:340, minWidth:340, background:'#0d1424', borderLeft:'1px solid rgba(99,179,237,0.08)', display:'flex', flexDirection:'column' },
  chatHeader: { padding:'16px', borderBottom:'1px solid rgba(99,179,237,0.08)', display:'flex', flexDirection:'column', gap:10 },
  chatAvatar: { width:36, height:36, borderRadius:10, background:'linear-gradient(135deg,#6366f1,#8b5cf6)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:18 },
  chatMessages: { flex:1, overflowY:'auto', padding:'16px', display:'flex', flexDirection:'column' },
  userBubble: { background:'linear-gradient(135deg,#6366f1,#8b5cf6)', color:'white', padding:'10px 14px', borderRadius:'16px 16px 4px 16px', fontSize:13, maxWidth:'85%', lineHeight:1.6, boxShadow:'0 4px 12px rgba(99,102,241,0.3)' },
  aiBubble: { background:'#1a2540', color:'#e2e8f0', padding:'10px 14px', borderRadius:'16px 16px 16px 4px', fontSize:13, maxWidth:'90%', lineHeight:1.6, border:'1px solid rgba(99,179,237,0.1)' },
  chatInputArea: { padding:'12px 16px', borderTop:'1px solid rgba(99,179,237,0.08)' },
  quickBtn: { background:'rgba(99,102,241,0.1)', border:'1px solid rgba(99,102,241,0.2)', color:'#818cf8', padding:'4px 10px', borderRadius:20, fontSize:11, cursor:'pointer', fontWeight:500 },
  quickChip: { background:'rgba(255,255,255,0.05)', border:'1px solid rgba(99,179,237,0.1)', color:'#94a3b8', padding:'4px 10px', borderRadius:20, fontSize:11, cursor:'pointer', fontWeight:500, marginRight:6, marginBottom:4 },
  sendBtn: { background:'linear-gradient(135deg,#6366f1,#8b5cf6)', color:'white', padding:'10px 16px', borderRadius:10, fontSize:16, fontWeight:700, border:'none', cursor:'pointer', flexShrink:0 },
};
