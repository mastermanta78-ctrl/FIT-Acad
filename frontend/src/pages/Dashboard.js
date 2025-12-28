import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import Navbar from '../components/Navbar';
import { motion } from 'framer-motion';
import { Calendar, Dumbbell, Trophy, MessageSquare, ArrowRight, Check, Lock } from 'lucide-react';
import axios from 'axios';
import { toast } from 'sonner';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const Dashboard = () => {
  const { user, refreshUser } = useAuth();
  const [todayWorkout, setTodayWorkout] = useState(null);
  const [workoutLoading, setWorkoutLoading] = useState(true);
  const [stats, setStats] = useState(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [workoutRes, statsRes] = await Promise.all([
          axios.get(`${API_URL}/api/workout/today`),
          axios.get(`${API_URL}/api/progress/stats`)
        ]);
        setTodayWorkout(workoutRes.data);
        setStats(statsRes.data);
      } catch (error) {
        console.error('Failed to fetch dashboard data:', error);
      } finally {
        setWorkoutLoading(false);
      }
    };

    fetchData();
  }, []);

  const handleCompleteWorkout = async () => {
    if (!todayWorkout?.workout?.plan_id) return;
    
    try {
      const response = await axios.post(`${API_URL}/api/workout/${todayWorkout.workout.plan_id}/complete`);
      toast.success(`Workout complete! ${response.data.new_streak} day streak!`);
      await refreshUser();
      setTodayWorkout(prev => ({
        ...prev,
        workout: { ...prev.workout, completed: true }
      }));
    } catch (error) {
      toast.error('Failed to complete workout');
    }
  };

  const sportInfo = {
    baseball: { name: 'Baseball', emoji: '⚾', color: 'bg-red-500/20 text-red-400' },
    hockey: { name: 'Hockey', emoji: '🏒', color: 'bg-blue-500/20 text-blue-400' },
    soccer: { name: 'Soccer', emoji: '⚽', color: 'bg-green-500/20 text-green-400' },
    football: { name: 'Football', emoji: '🏈', color: 'bg-orange-500/20 text-orange-400' },
    basketball: { name: 'Basketball', emoji: '🏀', color: 'bg-yellow-500/20 text-yellow-400' },
    track: { name: 'Track', emoji: '🏃', color: 'bg-purple-500/20 text-purple-400' }
  };

  const userSport = user?.profile?.sport || 'baseball';
  const currentSport = sportInfo[userSport] || sportInfo.baseball;

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="pt-20 pb-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
          {/* Welcome Header */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8"
          >
            <h1 className="font-heading font-bold text-2xl sm:text-3xl text-white mb-2">
              Welcome back, <span className="text-neon-green">{user?.name?.split(' ')[0]}</span>!
            </h1>
            <p className="text-text-muted flex items-center gap-2">
              <span className={`inline-flex items-center gap-1 px-2 py-1 rounded text-sm ${currentSport.color}`}>
                {currentSport.emoji} {currentSport.name}
              </span>
              {user?.is_premium ? (
                <span className="inline-flex items-center gap-1 px-2 py-1 rounded text-sm bg-accent-yellow/20 text-accent-yellow">
                  PRO
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 px-2 py-1 rounded text-sm bg-white/10 text-text-muted">
                  Free
                </span>
              )}
            </p>
          </motion.div>

          {/* Stats Grid */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-8"
          >
            <div className="glass-card p-4 text-center">
              <div className="text-3xl mb-1">🔥</div>
              <p className="font-heading font-bold text-2xl text-white">{user?.streak || 0}</p>
              <p className="text-sm text-text-muted">Day Streak</p>
            </div>
            <div className="glass-card p-4 text-center">
              <div className="text-3xl mb-1">💪</div>
              <p className="font-heading font-bold text-2xl text-white">{stats?.workouts_this_month || 0}</p>
              <p className="text-sm text-text-muted">This Month</p>
            </div>
            <div className="glass-card p-4 text-center">
              <div className="text-3xl mb-1">🎯</div>
              <p className="font-heading font-bold text-2xl text-white">{stats?.exercises_completed || 0}</p>
              <p className="text-sm text-text-muted">Exercises</p>
            </div>
            <div className="glass-card p-4 text-center">
              <div className="text-3xl mb-1">{currentSport.emoji}</div>
              <p className="font-heading font-bold text-2xl text-white capitalize">{user?.profile?.skill_level || 'Beginner'}</p>
              <p className="text-sm text-text-muted">Level</p>
            </div>
          </motion.div>

          {/* Main Content Grid */}
          <div className="grid lg:grid-cols-3 gap-6">
            {/* Today's Workout */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="lg:col-span-2"
            >
              <div className="glass-card p-6">
                <div className="flex items-center justify-between mb-6">
                  <h2 className="font-heading font-bold text-xl text-white flex items-center gap-2">
                    <Dumbbell className="w-5 h-5 text-neon-green" />
                    Today's Workout
                  </h2>
                  {todayWorkout?.has_workout && todayWorkout?.workout?.completed && (
                    <span className="flex items-center gap-1 px-3 py-1 bg-neon-green/20 text-neon-green text-sm rounded-full">
                      <Check className="w-4 h-4" /> Completed
                    </span>
                  )}
                </div>

                {workoutLoading ? (
                  <div className="flex items-center justify-center py-12">
                    <div className="w-8 h-8 border-2 border-neon-green border-t-transparent rounded-full animate-spin" />
                  </div>
                ) : !user?.profile?.sport ? (
                  <div className="text-center py-12">
                    <p className="text-text-muted mb-4">Complete your profile to get personalized workouts</p>
                    <Link to="/onboarding" className="btn-primary px-6 py-2">
                      <span>Complete Profile</span>
                    </Link>
                  </div>
                ) : !user?.is_premium ? (
                  <div className="text-center py-12">
                    <Lock className="w-12 h-12 text-text-muted mx-auto mb-4" />
                    <p className="text-text-muted mb-4">Daily workout plans are a PRO feature</p>
                    <Link to="/subscription" className="btn-primary px-6 py-2" data-testid="upgrade-workout-btn">
                      <span>Upgrade to PRO</span>
                    </Link>
                  </div>
                ) : todayWorkout?.has_workout ? (
                  <>
                    <div className="space-y-3 mb-6">
                      {todayWorkout.workout.exercises.map((exercise, index) => (
                        <div
                          key={index}
                          className={`p-4 rounded-lg bg-background/50 border border-white/5 ${
                            todayWorkout.workout.completed ? 'opacity-60' : ''
                          }`}
                        >
                          <div className="flex items-start justify-between">
                            <div>
                              <h3 className="font-medium text-white">{exercise.name}</h3>
                              <p className="text-sm text-text-muted">{exercise.description}</p>
                            </div>
                            <div className="text-right">
                              <p className="font-mono text-neon-green">{exercise.sets} x {exercise.reps}</p>
                              <p className="text-xs text-text-muted">Rest: {exercise.rest_seconds}s</p>
                            </div>
                          </div>
                          <div className="flex flex-wrap gap-2 mt-2">
                            {exercise.muscle_groups?.map((muscle) => (
                              <span key={muscle} className="px-2 py-1 bg-white/5 text-xs text-text-muted rounded">
                                {muscle}
                              </span>
                            ))}
                          </div>
                        </div>
                      ))}
                    </div>
                    {!todayWorkout.workout.completed && (
                      <button
                        onClick={handleCompleteWorkout}
                        className="w-full btn-primary py-3"
                        data-testid="complete-workout-btn"
                      >
                        <span className="flex items-center justify-center gap-2">
                          <Check className="w-5 h-5" style={{ transform: 'skewX(10deg)' }} />
                          Complete Workout
                        </span>
                      </button>
                    )}
                  </>
                ) : (
                  <div className="text-center py-12">
                    <p className="text-text-muted">No workout scheduled for today</p>
                  </div>
                )}
              </div>
            </motion.div>

            {/* Quick Actions */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="space-y-4"
            >
              <Link
                to="/exercises"
                className="glass-card p-4 flex items-center gap-4 hover:border-neon-green/50 transition-colors block"
                data-testid="exercises-link"
              >
                <div className="w-12 h-12 rounded-lg bg-neon-green/10 flex items-center justify-center">
                  <Dumbbell className="w-6 h-6 text-neon-green" />
                </div>
                <div className="flex-1">
                  <h3 className="font-medium text-white">Exercise Library</h3>
                  <p className="text-sm text-text-muted">Browse all exercises</p>
                </div>
                <ArrowRight className="w-5 h-5 text-text-muted" />
              </Link>

              <Link
                to="/calendar"
                className="glass-card p-4 flex items-center gap-4 hover:border-electric-blue/50 transition-colors block"
                data-testid="calendar-link"
              >
                <div className="w-12 h-12 rounded-lg bg-electric-blue/10 flex items-center justify-center">
                  <Calendar className="w-6 h-6 text-electric-blue" />
                </div>
                <div className="flex-1">
                  <h3 className="font-medium text-white">Calendar</h3>
                  <p className="text-sm text-text-muted">View your schedule</p>
                </div>
                <ArrowRight className="w-5 h-5 text-text-muted" />
              </Link>

              <Link
                to="/jarvis"
                className="glass-card p-4 flex items-center gap-4 hover:border-accent-yellow/50 transition-colors block"
                data-testid="jarvis-link"
              >
                <div className="w-12 h-12 rounded-lg bg-accent-yellow/10 flex items-center justify-center">
                  <MessageSquare className="w-6 h-6 text-accent-yellow" />
                </div>
                <div className="flex-1">
                  <h3 className="font-medium text-white">Ask Jarvis</h3>
                  <p className="text-sm text-text-muted">AI fitness coach</p>
                </div>
                <ArrowRight className="w-5 h-5 text-text-muted" />
              </Link>

              {!user?.is_premium && (
                <Link
                  to="/subscription"
                  className="glass-card p-4 flex items-center gap-4 border-2 border-neon-green/50 hover:bg-neon-green/5 transition-colors block"
                  data-testid="upgrade-link"
                >
                  <div className="w-12 h-12 rounded-lg bg-neon-green/10 flex items-center justify-center">
                    <Trophy className="w-6 h-6 text-neon-green" />
                  </div>
                  <div className="flex-1">
                    <h3 className="font-medium text-neon-green">Upgrade to PRO</h3>
                    <p className="text-sm text-text-muted">$15/month • Full access</p>
                  </div>
                  <ArrowRight className="w-5 h-5 text-neon-green" />
                </Link>
              )}
            </motion.div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default Dashboard;
