import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import Navbar from '../components/Navbar';
import { Input } from '../components/ui/input';
import { Button } from '../components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { motion } from 'framer-motion';
import { ArrowLeft, Save, LogOut } from 'lucide-react';
import { toast } from 'sonner';

const Profile = () => {
  const { user, updateProfile, logout } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    age: user?.profile?.age || '',
    height: user?.profile?.height || '',
    weight: user?.profile?.weight || '',
    sport: user?.profile?.sport || '',
    skill_level: user?.profile?.skill_level || ''
  });

  const sports = [
    { id: 'baseball', name: 'Baseball' },
    { id: 'hockey', name: 'Hockey' },
    { id: 'soccer', name: 'Soccer' },
    { id: 'football', name: 'Football' },
    { id: 'basketball', name: 'Basketball' },
    { id: 'track', name: 'Track & Field' }
  ];

  const handleChange = (field, value) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const handleSave = async () => {
    setLoading(true);
    try {
      await updateProfile({
        age: parseInt(formData.age) || null,
        height: parseFloat(formData.height) || null,
        weight: parseFloat(formData.weight) || null,
        sport: formData.sport || null,
        skill_level: formData.skill_level || null
      });
      toast.success('Profile updated!');
    } catch (error) {
      toast.error('Failed to update profile');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="pt-20 pb-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-2xl mx-auto">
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
              Your <span className="text-neon-green">Profile</span>
            </h1>
          </motion.div>

          {/* Profile Info */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="glass-card p-6 mb-6"
          >
            <div className="flex items-center gap-4 mb-6 pb-6 border-b border-white/10">
              <div className="w-16 h-16 rounded-full bg-gradient-to-br from-neon-green to-electric-blue flex items-center justify-center text-2xl font-heading font-bold text-black">
                {user?.name?.charAt(0).toUpperCase()}
              </div>
              <div>
                <h2 className="font-heading font-bold text-xl text-white">{user?.name}</h2>
                <p className="text-text-muted">{user?.email}</p>
              </div>
            </div>

            <div className="grid gap-6">
              {/* Age */}
              <div>
                <label className="block text-sm font-medium text-white mb-2">Age</label>
                <Input
                  type="number"
                  value={formData.age}
                  onChange={(e) => handleChange('age', e.target.value)}
                  placeholder="Enter your age"
                  min="13"
                  max="30"
                  className="bg-background border-white/10 text-white focus:border-neon-green"
                  data-testid="profile-age-input"
                />
              </div>

              {/* Height & Weight */}
              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-white mb-2">Height (inches)</label>
                  <Input
                    type="number"
                    value={formData.height}
                    onChange={(e) => handleChange('height', e.target.value)}
                    placeholder="e.g., 72"
                    min="48"
                    max="96"
                    className="bg-background border-white/10 text-white focus:border-neon-green"
                    data-testid="profile-height-input"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-white mb-2">Weight (lbs)</label>
                  <Input
                    type="number"
                    value={formData.weight}
                    onChange={(e) => handleChange('weight', e.target.value)}
                    placeholder="e.g., 175"
                    min="80"
                    max="400"
                    className="bg-background border-white/10 text-white focus:border-neon-green"
                    data-testid="profile-weight-input"
                  />
                </div>
              </div>

              {/* Sport */}
              <div>
                <label className="block text-sm font-medium text-white mb-2">Primary Sport</label>
                <Select value={formData.sport} onValueChange={(val) => handleChange('sport', val)}>
                  <SelectTrigger 
                    className="bg-background border-white/10 text-white focus:border-neon-green"
                    data-testid="profile-sport-select"
                  >
                    <SelectValue placeholder="Select your sport" />
                  </SelectTrigger>
                  <SelectContent className="bg-surface border-white/10">
                    {sports.map((sport) => (
                      <SelectItem key={sport.id} value={sport.id} className="text-white hover:bg-white/10">
                        {sport.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {/* Skill Level */}
              <div>
                <label className="block text-sm font-medium text-white mb-2">Skill Level</label>
                <Select value={formData.skill_level} onValueChange={(val) => handleChange('skill_level', val)}>
                  <SelectTrigger 
                    className="bg-background border-white/10 text-white focus:border-neon-green"
                    data-testid="profile-skill-select"
                  >
                    <SelectValue placeholder="Select your level" />
                  </SelectTrigger>
                  <SelectContent className="bg-surface border-white/10">
                    <SelectItem value="beginner" className="text-white hover:bg-white/10">Beginner</SelectItem>
                    <SelectItem value="intermediate" className="text-white hover:bg-white/10">Intermediate</SelectItem>
                    <SelectItem value="advanced" className="text-white hover:bg-white/10">Advanced</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <Button
              onClick={handleSave}
              disabled={loading}
              className="w-full btn-primary py-3 mt-6"
              data-testid="save-profile-btn"
            >
              <span className="flex items-center justify-center gap-2">
                {loading ? 'Saving...' : 'Save Changes'}
                {!loading && <Save className="w-4 h-4" style={{ transform: 'skewX(10deg)' }} />}
              </span>
            </Button>
          </motion.div>

          {/* Logout */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="glass-card p-6"
          >
            <button
              onClick={handleLogout}
              className="w-full flex items-center justify-center gap-2 py-3 text-red-400 hover:text-red-300 transition-colors"
              data-testid="profile-logout-btn"
            >
              <LogOut className="w-5 h-5" />
              Sign Out
            </button>
          </motion.div>
        </div>
      </main>
    </div>
  );
};

export default Profile;
