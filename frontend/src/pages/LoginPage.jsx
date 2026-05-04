import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { login } from '../services/api';

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const nav = useNavigate();

  const handleLogin = async (e) => {
    e.preventDefault();
    if (!email || !password) { setError('Please enter email and password'); return; }
    setLoading(true); setError('');
    try {
      const res = await login(email, password);
      localStorage.setItem('fincoach_token', res.data.access_token);
      localStorage.setItem('fincoach_user', JSON.stringify(res.data.user));
      nav('/dashboard');
    } catch (err) {
      setError('Login failed. Please try again.');
    } finally { setLoading(false); }
  };

  return (
    <div style={styles.bg}>
      <div style={styles.orb1} />
      <div style={styles.orb2} />
      <div style={styles.card}>
        <div style={styles.logo}>
          <div style={styles.logoIcon}>₹</div>
          <div>
            <div style={styles.logoText}><span style={{color:'#6366f1'}}>Fin</span><span style={{color:'white'}}>Coach</span> <span style={{color:'#10b981'}}>AI</span></div>
            <div style={styles.logoSub}>Smart Money Management · Powered by AI</div>
          </div>
        </div>
        <h2 style={styles.title}>Welcome Back</h2>
        <p style={styles.subtitle}>Sign in with any email & password</p>
        {error && <div style={styles.error}>{error}</div>}
        <form onSubmit={handleLogin} style={styles.form}>
          <div style={styles.field}>
            <label style={styles.label}>Email</label>
            <input type="email" value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com" />
          </div>
          <div style={styles.field}>
            <label style={styles.label}>Password</label>
            <input type="password" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Any password" />
          </div>
          <button className="btn-primary" type="submit" disabled={loading} style={{width:'100%',marginTop:8,padding:'14px',fontSize:16}}>
            {loading ? 'Signing in...' : 'Sign In →'}
          </button>
        </form>
        <p style={styles.footer}>
          No account? <Link to="/register" style={{color:'#6366f1',textDecoration:'none',fontWeight:600}}>Register for free</Link>
        </p>
      </div>
    </div>
  );
}

const styles = {
  bg: { minHeight:'100vh', display:'flex', alignItems:'center', justifyContent:'center', background:'#0a0e1a', position:'relative', overflow:'hidden' },
  orb1: { position:'absolute', width:500, height:500, borderRadius:'50%', background:'radial-gradient(circle, rgba(99,102,241,0.15) 0%, transparent 70%)', top:-100, left:-100, pointerEvents:'none' },
  orb2: { position:'absolute', width:400, height:400, borderRadius:'50%', background:'radial-gradient(circle, rgba(16,185,129,0.1) 0%, transparent 70%)', bottom:-100, right:-100, pointerEvents:'none' },
  card: { width:'100%', maxWidth:420, padding:'40px 36px', background:'rgba(20,29,53,0.9)', backdropFilter:'blur(20px)', border:'1px solid rgba(99,179,237,0.12)', borderRadius:20, position:'relative', zIndex:1 },
  logo: { display:'flex', alignItems:'center', gap:14, marginBottom:32 },
  logoIcon: { width:48, height:48, borderRadius:12, background:'linear-gradient(135deg,#6366f1,#8b5cf6)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:22, color:'white', fontWeight:700 },
  logoText: { fontSize:20, fontWeight:700, fontFamily:"'Space Grotesk',sans-serif" },
  logoSub: { fontSize:12, color:'#64748b', marginTop:1 },
  title: { fontSize:24, fontWeight:700, color:'white', marginBottom:6 },
  subtitle: { fontSize:13, color:'#64748b', marginBottom:24 },
  error: { background:'rgba(239,68,68,0.1)', border:'1px solid rgba(239,68,68,0.3)', color:'#fca5a5', padding:'10px 14px', borderRadius:10, marginBottom:16, fontSize:13 },
  form: { display:'flex', flexDirection:'column', gap:16 },
  field: { display:'flex', flexDirection:'column', gap:6 },
  label: { fontSize:13, color:'#94a3b8', fontWeight:500 },
  footer: { textAlign:'center', marginTop:24, fontSize:14, color:'#64748b' },
};
