import React, { useEffect, useRef } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { toast } from 'sonner';

const AuthCallback = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { googleAuth } = useAuth();
  const hasProcessed = useRef(false);

  useEffect(() => {
    // Prevent double processing in StrictMode
    if (hasProcessed.current) return;
    hasProcessed.current = true;

    const processAuth = async () => {
      // Extract session_id from URL fragment
      const hash = location.hash;
      const match = hash.match(/session_id=([^&]+)/);
      
      if (!match) {
        toast.error('Authentication failed');
        navigate('/login');
        return;
      }

      const sessionId = match[1];

      try {
        const user = await googleAuth(sessionId);
        toast.success('Welcome!');
        
        // Check if profile is complete
        if (!user.profile || !user.profile.sport) {
          navigate('/onboarding', { state: { user } });
        } else {
          navigate('/dashboard', { state: { user } });
        }
      } catch (error) {
        console.error('Auth callback error:', error);
        toast.error('Authentication failed');
        navigate('/login');
      }
    };

    processAuth();
  }, [location.hash, googleAuth, navigate]);

  return (
    <div className="min-h-screen bg-background flex items-center justify-center">
      <div className="text-center">
        <div className="w-12 h-12 border-4 border-neon-green border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        <p className="text-white font-heading">Signing you in...</p>
      </div>
    </div>
  );
};

export default AuthCallback;
