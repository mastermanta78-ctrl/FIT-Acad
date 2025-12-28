import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import Navbar from '../components/Navbar';
import { motion } from 'framer-motion';
import { Dumbbell, Lock, ChevronDown, ChevronUp, ArrowLeft } from 'lucide-react';
import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const Exercises = () => {
  const { sport: selectedSport } = useParams();
  const { user } = useAuth();
  const [sports, setSports] = useState([]);
  const [exercises, setExercises] = useState([]);
  const [activeSport, setActiveSport] = useState(selectedSport || user?.profile?.sport || 'baseball');
  const [loading, setLoading] = useState(true);
  const [expandedExercise, setExpandedExercise] = useState(null);

  useEffect(() => {
    const fetchSports = async () => {
      try {
        const response = await axios.get(`${API_URL}/api/sports`);
        setSports(response.data.sports);
      } catch (error) {
        console.error('Failed to fetch sports:', error);
      }
    };
    fetchSports();
  }, []);

  useEffect(() => {
    const fetchExercises = async () => {
      setLoading(true);
      try {
        const response = await axios.get(`${API_URL}/api/exercises/${activeSport}`);
        setExercises(response.data);
      } catch (error) {
        console.error('Failed to fetch exercises:', error);
      } finally {
        setLoading(false);
      }
    };
    
    if (activeSport) {
      fetchExercises();
    }
  }, [activeSport]);

  const difficultyColors = {
    beginner: 'bg-green-500/20 text-green-400',
    intermediate: 'bg-yellow-500/20 text-yellow-400',
    advanced: 'bg-red-500/20 text-red-400'
  };

  const currentSportInfo = sports.find(s => s.id === activeSport) || { name: 'Sport', icon: '🏃' };

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="pt-20 pb-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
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
              Exercise <span className="text-neon-green">Library</span>
            </h1>
            <p className="text-text-muted">
              {user?.is_premium ? (
                <>All exercises available • {exercises.length} exercises loaded</>
              ) : (
                <>Free tier: 5 exercises per sport • <Link to="/subscription" className="text-neon-green hover:underline">Upgrade for 30+</Link></>
              )}
            </p>
          </motion.div>

          {/* Sport Selector */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="flex overflow-x-auto gap-3 pb-4 mb-8 -mx-4 px-4 scrollbar-hide"
          >
            {sports.map((sport) => (
              <button
                key={sport.id}
                onClick={() => setActiveSport(sport.id)}
                className={`flex-shrink-0 px-4 py-3 rounded-lg border-2 transition-all ${
                  activeSport === sport.id
                    ? 'border-neon-green bg-neon-green/10'
                    : 'border-white/10 hover:border-white/30'
                }`}
                data-testid={`sport-filter-${sport.id}`}
              >
                <span className="text-2xl block mb-1">{sport.icon}</span>
                <span className={`text-sm font-medium ${activeSport === sport.id ? 'text-neon-green' : 'text-white'}`}>
                  {sport.name}
                </span>
              </button>
            ))}
          </motion.div>

          {/* Exercises List */}
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <div className="w-8 h-8 border-2 border-neon-green border-t-transparent rounded-full animate-spin" />
            </div>
          ) : exercises.length === 0 ? (
            <div className="text-center py-12">
              <Dumbbell className="w-12 h-12 text-text-muted mx-auto mb-4" />
              <p className="text-text-muted">No exercises found for this sport</p>
            </div>
          ) : (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.2 }}
              className="space-y-4"
            >
              {exercises.map((exercise, index) => (
                <motion.div
                  key={exercise.exercise_id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="glass-card overflow-hidden"
                >
                  <button
                    onClick={() => setExpandedExercise(expandedExercise === exercise.exercise_id ? null : exercise.exercise_id)}
                    className="w-full p-4 flex items-start gap-4 text-left"
                    data-testid={`exercise-${exercise.exercise_id}`}
                  >
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <h3 className="font-medium text-white">{exercise.name}</h3>
                        <span className={`px-2 py-0.5 rounded text-xs font-medium capitalize ${difficultyColors[exercise.difficulty]}`}>
                          {exercise.difficulty}
                        </span>
                        {exercise.is_premium && !user?.is_premium && (
                          <Lock className="w-4 h-4 text-text-muted" />
                        )}
                      </div>
                      <p className="text-sm text-text-muted line-clamp-1">{exercise.description}</p>
                    </div>
                    <div className="text-right flex-shrink-0">
                      <p className="font-mono text-neon-green">{exercise.sets} x {exercise.reps}</p>
                      <p className="text-xs text-text-muted">Rest: {exercise.rest_seconds}s</p>
                    </div>
                    <div className="flex-shrink-0">
                      {expandedExercise === exercise.exercise_id ? (
                        <ChevronUp className="w-5 h-5 text-text-muted" />
                      ) : (
                        <ChevronDown className="w-5 h-5 text-text-muted" />
                      )}
                    </div>
                  </button>

                  {/* Expanded Content */}
                  {expandedExercise === exercise.exercise_id && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: 'auto', opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      className="px-4 pb-4 border-t border-white/10"
                    >
                      <div className="pt-4 space-y-4">
                        <div>
                          <h4 className="text-sm font-medium text-white mb-2">Description</h4>
                          <p className="text-sm text-text-muted">{exercise.description}</p>
                        </div>

                        <div>
                          <h4 className="text-sm font-medium text-white mb-2">Muscle Groups</h4>
                          <div className="flex flex-wrap gap-2">
                            {exercise.muscle_groups?.map((muscle) => (
                              <span key={muscle} className="px-2 py-1 bg-electric-blue/10 text-electric-blue text-xs rounded capitalize">
                                {muscle}
                              </span>
                            ))}
                          </div>
                        </div>

                        {exercise.tips && exercise.tips.length > 0 && (
                          <div>
                            <h4 className="text-sm font-medium text-white mb-2">Tips</h4>
                            <ul className="space-y-1">
                              {exercise.tips.map((tip, i) => (
                                <li key={i} className="text-sm text-text-muted flex items-start gap-2">
                                  <span className="text-neon-green">•</span>
                                  {tip}
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    </motion.div>
                  )}
                </motion.div>
              ))}

              {/* Upgrade CTA for free users */}
              {!user?.is_premium && exercises.length === 5 && (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="glass-card p-8 text-center border-2 border-neon-green/30"
                >
                  <Lock className="w-12 h-12 text-neon-green mx-auto mb-4" />
                  <h3 className="font-heading font-bold text-xl text-white mb-2">
                    Unlock 25+ More Exercises
                  </h3>
                  <p className="text-text-muted mb-4">
                    Upgrade to PRO for full access to all {currentSportInfo.name} exercises
                  </p>
                  <Link to="/subscription" className="btn-primary px-6 py-3 inline-block" data-testid="upgrade-exercises-btn">
                    <span>Upgrade to PRO - $15/month</span>
                  </Link>
                </motion.div>
              )}
            </motion.div>
          )}
        </div>
      </main>
    </div>
  );
};

export default Exercises;
