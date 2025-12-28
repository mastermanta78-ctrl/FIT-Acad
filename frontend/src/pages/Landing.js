import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import Marquee from 'react-fast-marquee';
import { ArrowRight, Dumbbell, Calendar, MessageSquare, Trophy, Zap, Target } from 'lucide-react';

const Landing = () => {
  const sports = [
    { id: 'baseball', name: 'Baseball', image: 'https://images.unsplash.com/photo-1709134800909-3c9524b9cfac?w=800&q=80' },
    { id: 'hockey', name: 'Hockey', image: 'https://images.unsplash.com/photo-1729538686921-a8c97d937ed7?w=800&q=80' },
    { id: 'soccer', name: 'Soccer', image: 'https://images.unsplash.com/photo-1758979937001-d5ccdbd8a231?w=800&q=80' },
    { id: 'football', name: 'Football', image: 'https://images.unsplash.com/photo-1694879421876-dfe3f397884c?w=800&q=80' },
    { id: 'basketball', name: 'Basketball', image: 'https://images.unsplash.com/photo-1650072360848-42695de19807?w=800&q=80' },
    { id: 'track', name: 'Track', image: 'https://images.unsplash.com/photo-1709315957145-a4bad1feef28?w=800&q=80' },
  ];

  const features = [
    { icon: Dumbbell, title: '30+ Exercises', desc: 'Sport-specific workouts designed by coaches' },
    { icon: Calendar, title: 'Daily Plans', desc: 'Personalized schedules based on your goals' },
    { icon: MessageSquare, title: 'Jarvis AI', desc: 'Your 24/7 fitness coach assistant' },
    { icon: Trophy, title: 'Track Progress', desc: 'Build streaks and crush your goals' },
  ];

  return (
    <div className="min-h-screen bg-background noise-overlay">
      {/* Hero Section */}
      <section className="relative min-h-screen flex items-center overflow-hidden">
        {/* Background gradient */}
        <div className="absolute inset-0 bg-gradient-to-br from-neon-green/5 via-transparent to-electric-blue/5" />
        
        {/* Hero content */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 relative z-10">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="text-center max-w-4xl mx-auto"
          >
            {/* Badge */}
            <span className="inline-block px-4 py-2 bg-neon-green/10 border border-neon-green/30 text-neon-green text-sm font-bold mb-6 rounded-full">
              FOR HIGH SCHOOL & COLLEGE ATHLETES
            </span>

            {/* Main headline */}
            <h1 className="font-heading font-black text-4xl sm:text-5xl lg:text-7xl text-white leading-tight mb-6">
              TRAIN LIKE A
              <span className="block gradient-text">PRO ATHLETE</span>
            </h1>

            <p className="text-lg sm:text-xl text-text-muted max-w-2xl mx-auto mb-10">
              Sport-specific workouts tailored to your age, height, weight, and goals. 
              Get stronger, faster, and dominate your competition.
            </p>

            {/* CTA Buttons */}
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <Link
                to="/register"
                className="btn-primary px-8 py-4 text-lg flex items-center gap-2"
                data-testid="hero-cta-btn"
              >
                <span>Start Free</span>
                <ArrowRight className="w-5 h-5" style={{ transform: 'skewX(10deg)' }} />
              </Link>
              <Link
                to="/login"
                className="btn-secondary px-8 py-4 text-lg"
                data-testid="hero-login-btn"
              >
                <span>Sign In</span>
              </Link>
            </div>

            {/* Stats */}
            <div className="flex items-center justify-center gap-8 mt-12">
              <div className="text-center">
                <p className="font-heading font-bold text-3xl text-neon-green">180+</p>
                <p className="text-sm text-text-muted">Exercises</p>
              </div>
              <div className="w-px h-10 bg-white/20" />
              <div className="text-center">
                <p className="font-heading font-bold text-3xl text-electric-blue">6</p>
                <p className="text-sm text-text-muted">Sports</p>
              </div>
              <div className="w-px h-10 bg-white/20" />
              <div className="text-center">
                <p className="font-heading font-bold text-3xl text-accent-yellow">24/7</p>
                <p className="text-sm text-text-muted">AI Coach</p>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Marquee */}
      <div className="py-6 border-y border-white/10 bg-surface">
        <Marquee speed={50} gradient={false}>
          {['TRAIN HARDER', 'NO EXCUSES', 'DOMINATE', 'PUSH LIMITS', 'BE LEGENDARY', 'GRIND DAILY'].map((text, i) => (
            <span key={i} className="font-heading font-bold text-xl text-white mx-8">
              {text} <span className="text-neon-green">•</span>
            </span>
          ))}
        </Marquee>
      </div>

      {/* Sports Grid */}
      <section className="py-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center mb-12"
          >
            <h2 className="font-heading font-bold text-3xl sm:text-4xl text-white mb-4">
              CHOOSE YOUR <span className="text-neon-green">SPORT</span>
            </h2>
            <p className="text-text-muted max-w-xl mx-auto">
              Each sport has unique training needs. We've got specialized programs for all.
            </p>
          </motion.div>

          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            {sports.map((sport, index) => (
              <motion.div
                key={sport.id}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
                className="sport-card glass-card relative aspect-[4/3] overflow-hidden group cursor-pointer"
                data-testid={`sport-card-${sport.id}`}
              >
                <img
                  src={sport.image}
                  alt={sport.name}
                  className="absolute inset-0 w-full h-full object-cover"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/20 to-transparent" />
                <div className="absolute bottom-4 left-4 right-4">
                  <h3 className="font-heading font-bold text-xl text-white group-hover:text-neon-green transition-colors">
                    {sport.name}
                  </h3>
                  <p className="text-sm text-text-muted">30+ exercises</p>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-20 px-4 sm:px-6 lg:px-8 bg-surface">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center mb-12"
          >
            <h2 className="font-heading font-bold text-3xl sm:text-4xl text-white mb-4">
              EVERYTHING YOU <span className="text-electric-blue">NEED</span>
            </h2>
          </motion.div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {features.map((feature, index) => (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
                className="glass-card p-6 text-center"
              >
                <div className="w-14 h-14 mx-auto mb-4 rounded-lg bg-neon-green/10 flex items-center justify-center">
                  <feature.icon className="w-7 h-7 text-neon-green" />
                </div>
                <h3 className="font-heading font-bold text-lg text-white mb-2">{feature.title}</h3>
                <p className="text-sm text-text-muted">{feature.desc}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section className="py-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-5xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center mb-12"
          >
            <h2 className="font-heading font-bold text-3xl sm:text-4xl text-white mb-4">
              SIMPLE <span className="text-accent-yellow">PRICING</span>
            </h2>
          </motion.div>

          <div className="grid md:grid-cols-2 gap-8">
            {/* Free Plan */}
            <motion.div
              initial={{ opacity: 0, x: -20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              className="glass-card p-8"
              data-testid="free-plan-card"
            >
              <h3 className="font-heading font-bold text-2xl text-white mb-2">FREE</h3>
              <p className="text-4xl font-heading font-black text-white mb-6">
                $0<span className="text-lg text-text-muted">/month</span>
              </p>
              <ul className="space-y-3 mb-8">
                <li className="flex items-center gap-3 text-text-muted">
                  <Zap className="w-5 h-5 text-neon-green" />
                  5 exercises per sport
                </li>
                <li className="flex items-center gap-3 text-text-muted">
                  <Target className="w-5 h-5 text-neon-green" />
                  Basic exercise library
                </li>
                <li className="flex items-center gap-3 text-text-muted">
                  <MessageSquare className="w-5 h-5 text-neon-green" />
                  Limited Jarvis AI
                </li>
              </ul>
              <Link
                to="/register"
                className="btn-secondary w-full py-3 text-center block"
              >
                <span>Start Free</span>
              </Link>
            </motion.div>

            {/* Pro Plan */}
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              className="glass-card p-8 border-2 border-neon-green relative"
              data-testid="pro-plan-card"
            >
              <span className="absolute -top-3 left-1/2 -translate-x-1/2 px-4 py-1 bg-neon-green text-black text-xs font-bold">
                MOST POPULAR
              </span>
              <h3 className="font-heading font-bold text-2xl text-white mb-2">PRO</h3>
              <p className="text-4xl font-heading font-black text-neon-green mb-6">
                $15<span className="text-lg text-text-muted">/month</span>
              </p>
              <ul className="space-y-3 mb-8">
                <li className="flex items-center gap-3 text-white">
                  <Zap className="w-5 h-5 text-neon-green" />
                  30+ exercises per sport
                </li>
                <li className="flex items-center gap-3 text-white">
                  <Calendar className="w-5 h-5 text-neon-green" />
                  Daily workout plans
                </li>
                <li className="flex items-center gap-3 text-white">
                  <Target className="w-5 h-5 text-neon-green" />
                  Personalized to your stats
                </li>
                <li className="flex items-center gap-3 text-white">
                  <MessageSquare className="w-5 h-5 text-neon-green" />
                  Unlimited Jarvis AI
                </li>
                <li className="flex items-center gap-3 text-white">
                  <Trophy className="w-5 h-5 text-neon-green" />
                  Progress tracking & streaks
                </li>
              </ul>
              <Link
                to="/register"
                className="btn-primary w-full py-3 text-center block"
              >
                <span>Get Pro</span>
              </Link>
            </motion.div>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20 px-4 sm:px-6 lg:px-8 bg-gradient-to-br from-neon-green/10 to-electric-blue/10">
        <div className="max-w-3xl mx-auto text-center">
          <h2 className="font-heading font-black text-3xl sm:text-5xl text-white mb-6">
            READY TO <span className="text-neon-green">DOMINATE</span>?
          </h2>
          <p className="text-lg text-text-muted mb-8">
            Join thousands of athletes who are already training smarter.
          </p>
          <Link
            to="/register"
            className="btn-primary px-10 py-4 text-lg inline-flex items-center gap-2"
            data-testid="final-cta-btn"
          >
            <span>Start Your Journey</span>
            <ArrowRight className="w-5 h-5" style={{ transform: 'skewX(10deg)' }} />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 px-4 border-t border-white/10">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
          <span className="font-heading font-bold text-white">
            FIT<span className="text-neon-green">ACADEMY</span>
          </span>
          <p className="text-sm text-text-muted">
            © 2024 FitAcademy. Train like a champion.
          </p>
        </div>
      </footer>
    </div>
  );
};

export default Landing;
