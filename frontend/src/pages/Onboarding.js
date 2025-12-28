import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { ArrowRight, ArrowLeft } from 'lucide-react';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const Onboarding = () => {
  const [step, setStep] = useState(1);
  const [age, setAge] = useState('');
  const [height, setHeight] = useState('');
  const [weight, setWeight] = useState('');
  const [sport, setSport] = useState('');
  const [skillLevel, setSkillLevel] = useState('');
  const [sports, setSports] = useState([]);
  const [loading, setLoading] = useState(false);
  const { user, updateProfile } = useAuth();
  const navigate = useNavigate();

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

  const handleNext = () => {
    if (step === 1) {
      if (!age || parseInt(age) < 13 || parseInt(age) > 30) {
        toast.error('Please enter a valid age (13-30)');
        return;
      }
    } else if (step === 2) {
      if (!height || parseFloat(height) < 48 || parseFloat(height) > 96) {
        toast.error('Please enter a valid height (48-96 inches)');
        return;
      }
      if (!weight || parseFloat(weight) < 80 || parseFloat(weight) > 400) {
        toast.error('Please enter a valid weight (80-400 lbs)');
        return;
      }
    } else if (step === 3) {
      if (!sport) {
        toast.error('Please select your sport');
        return;
      }
    }
    setStep(step + 1);
  };

  const handleBack = () => {
    setStep(step - 1);
  };

  const handleComplete = async () => {
    if (!skillLevel) {
      toast.error('Please select your skill level');
      return;
    }

    setLoading(true);
    try {
      await updateProfile({
        age: parseInt(age),
        height: parseFloat(height),
        weight: parseFloat(weight),
        sport,
        skill_level: skillLevel
      });
      toast.success('Profile complete! Let\'s train!');
      navigate('/dashboard');
    } catch (error) {
      toast.error('Failed to save profile');
    } finally {
      setLoading(false);
    }
  };

  const stepContent = {
    1: (
      <motion.div
        initial={{ opacity: 0, x: 20 }}
        animate={{ opacity: 1, x: 0 }}
        exit={{ opacity: 0, x: -20 }}
        className="space-y-6"
      >
        <div className="text-center">
          <h2 className="font-heading font-bold text-2xl text-white mb-2">How old are you?</h2>
          <p className="text-text-muted">We'll customize your workouts based on your age</p>
        </div>
        <div className="max-w-xs mx-auto">
          <Input
            type="number"
            value={age}
            onChange={(e) => setAge(e.target.value)}
            placeholder="Enter your age"
            min="13"
            max="30"
            className="text-center text-2xl bg-background border-white/10 text-white focus:border-neon-green"
            data-testid="age-input"
          />
        </div>
      </motion.div>
    ),
    2: (
      <motion.div
        initial={{ opacity: 0, x: 20 }}
        animate={{ opacity: 1, x: 0 }}
        exit={{ opacity: 0, x: -20 }}
        className="space-y-6"
      >
        <div className="text-center">
          <h2 className="font-heading font-bold text-2xl text-white mb-2">Your measurements</h2>
          <p className="text-text-muted">Used to calculate personalized exercises</p>
        </div>
        <div className="max-w-xs mx-auto space-y-4">
          <div>
            <label className="block text-sm font-medium text-white mb-2">Height (inches)</label>
            <Input
              type="number"
              value={height}
              onChange={(e) => setHeight(e.target.value)}
              placeholder="e.g., 72"
              min="48"
              max="96"
              className="bg-background border-white/10 text-white focus:border-neon-green"
              data-testid="height-input"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-white mb-2">Weight (lbs)</label>
            <Input
              type="number"
              value={weight}
              onChange={(e) => setWeight(e.target.value)}
              placeholder="e.g., 175"
              min="80"
              max="400"
              className="bg-background border-white/10 text-white focus:border-neon-green"
              data-testid="weight-input"
            />
          </div>
        </div>
      </motion.div>
    ),
    3: (
      <motion.div
        initial={{ opacity: 0, x: 20 }}
        animate={{ opacity: 1, x: 0 }}
        exit={{ opacity: 0, x: -20 }}
        className="space-y-6"
      >
        <div className="text-center">
          <h2 className="font-heading font-bold text-2xl text-white mb-2">Select your sport</h2>
          <p className="text-text-muted">Get training programs designed for your sport</p>
        </div>
        <div className="grid grid-cols-2 gap-4 max-w-md mx-auto">
          {sports.map((s) => (
            <button
              key={s.id}
              onClick={() => setSport(s.id)}
              className={`p-4 rounded-lg border-2 transition-all ${
                sport === s.id
                  ? 'border-neon-green bg-neon-green/10'
                  : 'border-white/10 hover:border-white/30'
              }`}
              data-testid={`sport-btn-${s.id}`}
            >
              <span className="text-3xl block mb-2">{s.icon}</span>
              <span className="font-medium text-white">{s.name}</span>
            </button>
          ))}
        </div>
      </motion.div>
    ),
    4: (
      <motion.div
        initial={{ opacity: 0, x: 20 }}
        animate={{ opacity: 1, x: 0 }}
        exit={{ opacity: 0, x: -20 }}
        className="space-y-6"
      >
        <div className="text-center">
          <h2 className="font-heading font-bold text-2xl text-white mb-2">Your experience level</h2>
          <p className="text-text-muted">We'll adjust difficulty accordingly</p>
        </div>
        <div className="max-w-md mx-auto space-y-3">
          {[
            { id: 'beginner', label: 'Beginner', desc: 'New to structured training' },
            { id: 'intermediate', label: 'Intermediate', desc: '1-3 years of experience' },
            { id: 'advanced', label: 'Advanced', desc: '3+ years of serious training' }
          ].map((level) => (
            <button
              key={level.id}
              onClick={() => setSkillLevel(level.id)}
              className={`w-full p-4 rounded-lg border-2 text-left transition-all ${
                skillLevel === level.id
                  ? 'border-neon-green bg-neon-green/10'
                  : 'border-white/10 hover:border-white/30'
              }`}
              data-testid={`skill-btn-${level.id}`}
            >
              <span className="font-medium text-white block">{level.label}</span>
              <span className="text-sm text-text-muted">{level.desc}</span>
            </button>
          ))}
        </div>
      </motion.div>
    )
  };

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Progress */}
      <div className="p-4">
        <div className="max-w-md mx-auto">
          <div className="flex items-center gap-2 mb-2">
            {[1, 2, 3, 4].map((s) => (
              <div
                key={s}
                className={`h-2 flex-1 rounded-full transition-colors ${
                  s <= step ? 'bg-neon-green' : 'bg-white/10'
                }`}
              />
            ))}
          </div>
          <p className="text-sm text-text-muted text-center">Step {step} of 4</p>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 flex items-center justify-center px-4">
        <AnimatePresence mode="wait">
          {stepContent[step]}
        </AnimatePresence>
      </div>

      {/* Navigation */}
      <div className="p-4 border-t border-white/10">
        <div className="max-w-md mx-auto flex items-center gap-4">
          {step > 1 && (
            <Button
              onClick={handleBack}
              variant="outline"
              className="flex-1 btn-secondary py-3"
              data-testid="back-btn"
            >
              <span className="flex items-center justify-center gap-2">
                <ArrowLeft className="w-4 h-4" style={{ transform: 'skewX(10deg)' }} />
                Back
              </span>
            </Button>
          )}
          {step < 4 ? (
            <Button
              onClick={handleNext}
              className="flex-1 btn-primary py-3"
              data-testid="next-btn"
            >
              <span className="flex items-center justify-center gap-2">
                Next
                <ArrowRight className="w-4 h-4" style={{ transform: 'skewX(10deg)' }} />
              </span>
            </Button>
          ) : (
            <Button
              onClick={handleComplete}
              disabled={loading}
              className="flex-1 btn-primary py-3"
              data-testid="complete-btn"
            >
              <span className="flex items-center justify-center gap-2">
                {loading ? 'Saving...' : 'Start Training'}
                {!loading && <ArrowRight className="w-4 h-4" style={{ transform: 'skewX(10deg)' }} />}
              </span>
            </Button>
          )}
        </div>
      </div>
    </div>
  );
};

export default Onboarding;
