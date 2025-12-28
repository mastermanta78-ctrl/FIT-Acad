import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import Navbar from '../components/Navbar';
import { Calendar } from '../components/ui/calendar';
import { motion } from 'framer-motion';
import { ArrowLeft, Check, X, Lock } from 'lucide-react';
import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const WorkoutCalendar = () => {
  const { user } = useAuth();
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [workouts, setWorkouts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchCalendarData = async () => {
      setLoading(true);
      try {
        const month = selectedDate.getMonth() + 1;
        const year = selectedDate.getFullYear();
        const response = await axios.get(`${API_URL}/api/workout/calendar?month=${month}&year=${year}`);
        setWorkouts(response.data.workouts);
      } catch (error) {
        console.error('Failed to fetch calendar data:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchCalendarData();
  }, [selectedDate]);

  const getWorkoutForDate = (date) => {
    const dateStr = date.toISOString().split('T')[0];
    return workouts.find(w => w.date === dateStr);
  };

  const modifiers = {
    completed: (date) => {
      const workout = getWorkoutForDate(date);
      return workout?.completed === true;
    },
    scheduled: (date) => {
      const workout = getWorkoutForDate(date);
      return workout && !workout.completed;
    }
  };

  const modifiersStyles = {
    completed: {
      backgroundColor: 'rgba(57, 255, 20, 0.2)',
      border: '1px solid #39FF14',
      borderRadius: '4px'
    },
    scheduled: {
      backgroundColor: 'rgba(0, 212, 255, 0.2)',
      border: '1px solid #00D4FF',
      borderRadius: '4px'
    }
  };

  const selectedWorkout = getWorkoutForDate(selectedDate);

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="pt-20 pb-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-5xl mx-auto">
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
              Workout <span className="text-electric-blue">Calendar</span>
            </h1>
            <p className="text-text-muted">
              Track your training schedule and progress
            </p>
          </motion.div>

          {!user?.is_premium ? (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card p-12 text-center"
            >
              <Lock className="w-16 h-16 text-text-muted mx-auto mb-4" />
              <h2 className="font-heading font-bold text-2xl text-white mb-2">
                Calendar is a PRO Feature
              </h2>
              <p className="text-text-muted mb-6 max-w-md mx-auto">
                Upgrade to PRO to get personalized daily workout schedules and track your progress over time.
              </p>
              <Link to="/subscription" className="btn-primary px-8 py-3 inline-block" data-testid="upgrade-calendar-btn">
                <span>Upgrade to PRO - $15/month</span>
              </Link>
            </motion.div>
          ) : (
            <div className="grid lg:grid-cols-2 gap-8">
              {/* Calendar */}
              <motion.div
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.1 }}
                className="glass-card p-6"
              >
                <Calendar
                  mode="single"
                  selected={selectedDate}
                  onSelect={(date) => date && setSelectedDate(date)}
                  modifiers={modifiers}
                  modifiersStyles={modifiersStyles}
                  className="w-full"
                  classNames={{
                    months: "flex flex-col sm:flex-row space-y-4 sm:space-x-4 sm:space-y-0",
                    month: "space-y-4 w-full",
                    caption: "flex justify-center pt-1 relative items-center",
                    caption_label: "text-sm font-heading font-bold text-white",
                    nav: "space-x-1 flex items-center",
                    nav_button: "h-7 w-7 bg-transparent p-0 text-text-muted hover:text-white",
                    nav_button_previous: "absolute left-1",
                    nav_button_next: "absolute right-1",
                    table: "w-full border-collapse space-y-1",
                    head_row: "flex",
                    head_cell: "text-text-muted rounded-md w-9 font-normal text-[0.8rem] flex-1 text-center",
                    row: "flex w-full mt-2",
                    cell: "text-center text-sm p-0 relative flex-1 flex items-center justify-center",
                    day: "h-9 w-9 p-0 font-normal text-white hover:bg-white/10 rounded-md",
                    day_selected: "bg-neon-green text-black hover:bg-neon-green/80",
                    day_today: "border-2 border-electric-blue",
                    day_outside: "text-text-muted opacity-50",
                    day_disabled: "text-text-muted opacity-50",
                  }}
                />

                {/* Legend */}
                <div className="flex items-center gap-6 mt-6 pt-6 border-t border-white/10">
                  <div className="flex items-center gap-2">
                    <div className="w-4 h-4 bg-neon-green/20 border border-neon-green rounded" />
                    <span className="text-sm text-text-muted">Completed</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-4 h-4 bg-electric-blue/20 border border-electric-blue rounded" />
                    <span className="text-sm text-text-muted">Scheduled</span>
                  </div>
                </div>
              </motion.div>

              {/* Selected Day Info */}
              <motion.div
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.2 }}
                className="glass-card p-6"
              >
                <h2 className="font-heading font-bold text-lg text-white mb-4">
                  {selectedDate.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}
                </h2>

                {loading ? (
                  <div className="flex items-center justify-center py-12">
                    <div className="w-8 h-8 border-2 border-neon-green border-t-transparent rounded-full animate-spin" />
                  </div>
                ) : selectedWorkout ? (
                  <div>
                    <div className={`inline-flex items-center gap-2 px-3 py-1 rounded-full text-sm mb-4 ${
                      selectedWorkout.completed 
                        ? 'bg-neon-green/20 text-neon-green'
                        : 'bg-electric-blue/20 text-electric-blue'
                    }`}>
                      {selectedWorkout.completed ? (
                        <>
                          <Check className="w-4 h-4" />
                          Completed
                        </>
                      ) : (
                        <>
                          <X className="w-4 h-4" />
                          Not Completed
                        </>
                      )}
                    </div>

                    <div className="space-y-2">
                      <p className="text-text-muted">
                        <span className="text-white">Sport:</span> {selectedWorkout.sport?.charAt(0).toUpperCase() + selectedWorkout.sport?.slice(1)}
                      </p>
                    </div>
                  </div>
                ) : (
                  <div className="text-center py-8">
                    <p className="text-text-muted">No workout scheduled for this day</p>
                  </div>
                )}
              </motion.div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
};

export default WorkoutCalendar;
