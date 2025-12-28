import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import Navbar from '../components/Navbar';
import { motion } from 'framer-motion';
import { ArrowLeft, Check, Crown, Zap, Calendar, MessageSquare, Trophy, Target } from 'lucide-react';
import axios from 'axios';
import { toast } from 'sonner';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const Subscription = () => {
  const { user, refreshUser } = useAuth();
  const [loading, setLoading] = useState(false);

  const handleSubscribe = async () => {
    setLoading(true);
    try {
      const response = await axios.post(`${API_URL}/api/subscription/checkout`, {
        origin_url: window.location.origin
      });
      
      if (response.data.checkout_url) {
        window.location.href = response.data.checkout_url;
      }
    } catch (error) {
      toast.error('Failed to start checkout');
    } finally {
      setLoading(false);
    }
  };

  const features = [
    { icon: Zap, title: '30+ exercises per sport', desc: 'Full library of sport-specific workouts' },
    { icon: Calendar, title: 'Daily workout plans', desc: 'Personalized schedules generated for you' },
    { icon: Target, title: 'Customized to your stats', desc: 'Based on your age, height, weight, and skill' },
    { icon: MessageSquare, title: 'Unlimited Jarvis AI', desc: '24/7 access to your AI fitness coach' },
    { icon: Trophy, title: 'Progress tracking', desc: 'Track streaks and monitor your gains' }
  ];

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="pt-20 pb-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto">
          {/* Header */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8"
          >
            <Link to="/dashboard" className="inline-flex items-center gap-2 text-text-muted hover:text-white mb-4">
              <ArrowLeft className="w-4 h-4" />
              Back to Dashboard
            </Link>
            <h1 className="font-heading font-bold text-2xl sm:text-3xl text-white mb-2">
              {user?.is_premium ? (
                <>Your <span className="text-accent-yellow">PRO</span> Subscription</>
              ) : (
                <>Upgrade to <span className="text-neon-green">PRO</span></>
              )}
            </h1>
          </motion.div>

          {user?.is_premium ? (
            /* Already subscribed */
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card p-8 text-center"
            >
              <div className="w-20 h-20 rounded-2xl bg-accent-yellow/20 mx-auto mb-4 flex items-center justify-center">
                <Crown className="w-10 h-10 text-accent-yellow" />
              </div>
              <h2 className="font-heading font-bold text-2xl text-white mb-2">
                You're a PRO Member!
              </h2>
              <p className="text-text-muted mb-6">
                Enjoy full access to all exercises, daily plans, and Jarvis AI.
              </p>
              <p className="text-sm text-text-muted">
                Member since: {user.premium_since ? new Date(user.premium_since).toLocaleDateString() : 'N/A'}
              </p>
            </motion.div>
          ) : (
            /* Subscription options */
            <div className="grid lg:grid-cols-2 gap-8">
              {/* Features */}
              <motion.div
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                className="space-y-4"
              >
                <h2 className="font-heading font-bold text-xl text-white mb-6">
                  What you get with PRO:
                </h2>
                {features.map((feature, index) => (
                  <motion.div
                    key={feature.title}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: index * 0.1 }}
                    className="flex items-start gap-4"
                  >
                    <div className="w-10 h-10 rounded-lg bg-neon-green/10 flex items-center justify-center flex-shrink-0">
                      <feature.icon className="w-5 h-5 text-neon-green" />
                    </div>
                    <div>
                      <h3 className="font-medium text-white">{feature.title}</h3>
                      <p className="text-sm text-text-muted">{feature.desc}</p>
                    </div>
                  </motion.div>
                ))}
              </motion.div>

              {/* Pricing Card */}
              <motion.div
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                className="glass-card p-8 border-2 border-neon-green"
              >
                <div className="text-center mb-6">
                  <span className="inline-block px-3 py-1 bg-neon-green/20 text-neon-green text-sm font-bold rounded-full mb-4">
                    RECOMMENDED
                  </span>
                  <h3 className="font-heading font-bold text-3xl text-white mb-2">PRO</h3>
                  <div className="flex items-end justify-center gap-1">
                    <span className="font-heading font-black text-5xl text-neon-green">$15</span>
                    <span className="text-text-muted mb-2">/month</span>
                  </div>
                </div>

                <div className="space-y-3 mb-8">
                  {[
                    'All 30+ exercises per sport',
                    'Personalized daily workout plans',
                    'Unlimited Jarvis AI conversations',
                    'Full calendar & scheduling',
                    'Progress tracking & streaks',
                    'Priority support'
                  ].map((item, i) => (
                    <div key={i} className="flex items-center gap-3">
                      <Check className="w-5 h-5 text-neon-green flex-shrink-0" />
                      <span className="text-white">{item}</span>
                    </div>
                  ))}
                </div>

                <button
                  onClick={handleSubscribe}
                  disabled={loading}
                  className="w-full btn-primary py-4 text-lg disabled:opacity-50"
                  data-testid="subscribe-btn"
                >
                  <span className="flex items-center justify-center gap-2">
                    {loading ? 'Processing...' : 'Subscribe Now'}
                    {!loading && <Crown className="w-5 h-5" style={{ transform: 'skewX(10deg)' }} />}
                  </span>
                </button>

                <p className="text-center text-sm text-text-muted mt-4">
                  Cancel anytime • Secure payment
                </p>
              </motion.div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
};

export default Subscription;
