import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import Navbar from '../components/Navbar';
import { motion } from 'framer-motion';
import { Check, Crown, Loader2 } from 'lucide-react';
import axios from 'axios';
import { toast } from 'sonner';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const SubscriptionSuccess = () => {
  const [searchParams] = useSearchParams();
  const { refreshUser } = useAuth();
  const [status, setStatus] = useState('checking'); // checking, success, error
  const [attempts, setAttempts] = useState(0);

  useEffect(() => {
    const sessionId = searchParams.get('session_id');
    if (!sessionId) {
      setStatus('error');
      return;
    }

    const checkStatus = async () => {
      try {
        const response = await axios.get(`${API_URL}/api/subscription/status/${sessionId}`);
        
        if (response.data.payment_status === 'paid' || response.data.is_premium) {
          setStatus('success');
          await refreshUser();
          toast.success('Welcome to PRO!');
        } else if (attempts < 5) {
          // Poll again
          setTimeout(() => setAttempts(a => a + 1), 2000);
        } else {
          setStatus('error');
        }
      } catch (error) {
        if (attempts < 5) {
          setTimeout(() => setAttempts(a => a + 1), 2000);
        } else {
          setStatus('error');
        }
      }
    };

    checkStatus();
  }, [searchParams, attempts, refreshUser]);

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="pt-20 pb-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-lg mx-auto">
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="glass-card p-12 text-center"
          >
            {status === 'checking' && (
              <>
                <div className="w-20 h-20 rounded-full bg-neon-green/20 mx-auto mb-6 flex items-center justify-center">
                  <Loader2 className="w-10 h-10 text-neon-green animate-spin" />
                </div>
                <h1 className="font-heading font-bold text-2xl text-white mb-2">
                  Processing Payment...
                </h1>
                <p className="text-text-muted">
                  Please wait while we confirm your subscription.
                </p>
              </>
            )}

            {status === 'success' && (
              <>
                <div className="w-20 h-20 rounded-full bg-neon-green/20 mx-auto mb-6 flex items-center justify-center">
                  <Check className="w-10 h-10 text-neon-green" />
                </div>
                <h1 className="font-heading font-bold text-2xl text-white mb-2">
                  Welcome to <span className="text-neon-green">PRO</span>!
                </h1>
                <p className="text-text-muted mb-8">
                  Your subscription is now active. You have full access to all exercises, daily workout plans, and unlimited Jarvis AI.
                </p>
                <div className="space-y-3">
                  <Link
                    to="/dashboard"
                    className="btn-primary w-full py-3 block"
                    data-testid="go-dashboard-btn"
                  >
                    <span className="flex items-center justify-center gap-2">
                      Go to Dashboard
                      <Crown className="w-5 h-5" style={{ transform: 'skewX(10deg)' }} />
                    </span>
                  </Link>
                  <Link
                    to="/exercises"
                    className="btn-secondary w-full py-3 block"
                  >
                    <span>Browse All Exercises</span>
                  </Link>
                </div>
              </>
            )}

            {status === 'error' && (
              <>
                <div className="w-20 h-20 rounded-full bg-red-500/20 mx-auto mb-6 flex items-center justify-center">
                  <span className="text-4xl">⚠️</span>
                </div>
                <h1 className="font-heading font-bold text-2xl text-white mb-2">
                  Something Went Wrong
                </h1>
                <p className="text-text-muted mb-8">
                  We couldn't verify your payment. If you were charged, please contact support.
                </p>
                <Link
                  to="/subscription"
                  className="btn-secondary w-full py-3 block"
                >
                  <span>Try Again</span>
                </Link>
              </>
            )}
          </motion.div>
        </div>
      </main>
    </div>
  );
};

export default SubscriptionSuccess;
