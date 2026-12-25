import { useEffect, useState } from 'react';
import { placement } from '../../services/placement';
import { useAuth } from '../../hooks/useAuth';

export default function useDashboardPlacement() {
  const { user } = useAuth();
  const [result, setResult] = useState(undefined);
  const [error, setError] = useState('');
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const refresh = () => setRetry(n => n + 1);
    window.addEventListener('focus', refresh);
    return () => window.removeEventListener('focus', refresh);
  }, []);
  const pending = user?.onboarding_required;
  useEffect(() => {
    if (user?.role !== 'student') return;
    let active = true;
    setError('');
    placement('/dashboard?include_active=true')
      .then(data => { if (active) setResult(data); })
      .catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [user?.role, user?.id, pending, retry]);

  useEffect(() => {
    if (!result?.stage?.profile?.plan.pending && result?.stage?.summary!==null && !result?.stage?.progress.some(c=>c.summary===null)) return;
    const timer = setTimeout(()=>setRetry(n=>n+1), 8000);
    return ()=>clearTimeout(timer);
  }, [result]);

  return { result, error, reload: () => setRetry(n => n+1) };
}
