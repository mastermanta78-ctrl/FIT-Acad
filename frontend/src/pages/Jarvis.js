import React, { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import Navbar from '../components/Navbar';
import { Input } from '../components/ui/input';
import { motion, AnimatePresence } from 'framer-motion';
import { ArrowLeft, Send, Bot, User, Sparkles } from 'lucide-react';
import axios from 'axios';
import { toast } from 'sonner';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const Jarvis = () => {
  const { user } = useAuth();
  const [message, setMessage] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [suggestions, setSuggestions] = useState([
    "What's the best warm-up routine?",
    "How do I improve my form?",
    "Best nutrition before a game?"
  ]);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    // Fetch chat history
    const fetchHistory = async () => {
      try {
        const response = await axios.get(`${API_URL}/api/jarvis/history?limit=10`);
        const history = response.data.history.flatMap(h => [
          { type: 'user', content: h.message },
          { type: 'jarvis', content: h.response }
        ]);
        setMessages(history);
      } catch (error) {
        console.error('Failed to fetch chat history:', error);
      }
    };
    fetchHistory();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async (text = message) => {
    if (!text.trim()) return;

    const userMessage = text.trim();
    setMessage('');
    setMessages(prev => [...prev, { type: 'user', content: userMessage }]);
    setLoading(true);

    try {
      const response = await axios.post(`${API_URL}/api/jarvis/chat`, {
        message: userMessage
      });
      
      setMessages(prev => [...prev, { type: 'jarvis', content: response.data.response }]);
      if (response.data.suggestions?.length > 0) {
        setSuggestions(response.data.suggestions);
      }
    } catch (error) {
      toast.error('Jarvis is temporarily unavailable');
      setMessages(prev => [...prev, { 
        type: 'jarvis', 
        content: "I'm having trouble connecting right now. Please try again in a moment." 
      }]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <Navbar />
      
      <main className="flex-1 flex flex-col pt-16">
        {/* Header */}
        <div className="px-4 sm:px-6 lg:px-8 py-4 border-b border-white/10">
          <div className="max-w-3xl mx-auto">
            <Link to="/dashboard" className="inline-flex items-center gap-2 text-text-muted hover:text-white mb-2">
              <ArrowLeft className="w-4 h-4" />
              Back to Dashboard
            </Link>
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-neon-green to-electric-blue flex items-center justify-center">
                <Bot className="w-6 h-6 text-black" />
              </div>
              <div>
                <h1 className="font-heading font-bold text-xl text-white">Jarvis</h1>
                <p className="text-sm text-text-muted">Your AI Fitness Coach</p>
              </div>
            </div>
          </div>
        </div>

        {/* Chat Area */}
        <div className="flex-1 overflow-y-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="max-w-3xl mx-auto space-y-4">
            {messages.length === 0 && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="text-center py-12"
              >
                <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-neon-green/20 to-electric-blue/20 mx-auto mb-4 flex items-center justify-center">
                  <Sparkles className="w-10 h-10 text-neon-green" />
                </div>
                <h2 className="font-heading font-bold text-2xl text-white mb-2">
                  Hey {user?.name?.split(' ')[0]}! I'm Jarvis.
                </h2>
                <p className="text-text-muted max-w-md mx-auto">
                  Ask me anything about exercises, nutrition, injuries, or training for your sport. I'm here to help you become a better athlete!
                </p>
              </motion.div>
            )}

            <AnimatePresence>
              {messages.map((msg, index) => (
                <motion.div
                  key={index}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  className={`flex gap-3 ${msg.type === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  {msg.type === 'jarvis' && (
                    <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-neon-green to-electric-blue flex items-center justify-center flex-shrink-0">
                      <Bot className="w-5 h-5 text-black" />
                    </div>
                  )}
                  <div
                    className={`max-w-[80%] p-4 rounded-2xl ${
                      msg.type === 'user'
                        ? 'chat-bubble-user rounded-br-sm'
                        : 'chat-bubble-jarvis rounded-bl-sm'
                    }`}
                  >
                    <p className={`text-sm whitespace-pre-wrap ${msg.type === 'user' ? 'text-black' : 'text-white'}`}>
                      {msg.content}
                    </p>
                  </div>
                  {msg.type === 'user' && (
                    <div className="w-8 h-8 rounded-lg bg-white/10 flex items-center justify-center flex-shrink-0">
                      <User className="w-5 h-5 text-white" />
                    </div>
                  )}
                </motion.div>
              ))}
            </AnimatePresence>

            {loading && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="flex gap-3"
              >
                <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-neon-green to-electric-blue flex items-center justify-center flex-shrink-0">
                  <Bot className="w-5 h-5 text-black" />
                </div>
                <div className="chat-bubble-jarvis rounded-2xl rounded-bl-sm p-4">
                  <div className="flex gap-1">
                    <div className="w-2 h-2 bg-neon-green rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                    <div className="w-2 h-2 bg-neon-green rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                    <div className="w-2 h-2 bg-neon-green rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                  </div>
                </div>
              </motion.div>
            )}

            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Suggestions */}
        {messages.length === 0 && (
          <div className="px-4 sm:px-6 lg:px-8 pb-4">
            <div className="max-w-3xl mx-auto">
              <p className="text-sm text-text-muted mb-2">Try asking:</p>
              <div className="flex flex-wrap gap-2">
                {suggestions.map((suggestion, index) => (
                  <button
                    key={index}
                    onClick={() => handleSend(suggestion)}
                    className="px-4 py-2 bg-white/5 border border-white/10 rounded-full text-sm text-white hover:bg-white/10 transition-colors"
                    data-testid={`suggestion-${index}`}
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Input Area */}
        <div className="px-4 sm:px-6 lg:px-8 py-4 border-t border-white/10 bg-background">
          <div className="max-w-3xl mx-auto">
            <div className="flex gap-3">
              <Input
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Ask Jarvis anything..."
                disabled={loading}
                className="flex-1 bg-surface border-white/10 text-white placeholder:text-text-muted focus:border-neon-green"
                data-testid="jarvis-input"
              />
              <button
                onClick={() => handleSend()}
                disabled={loading || !message.trim()}
                className="btn-primary px-4 py-2 disabled:opacity-50 disabled:cursor-not-allowed"
                data-testid="jarvis-send-btn"
              >
                <span>
                  <Send className="w-5 h-5" style={{ transform: 'skewX(10deg)' }} />
                </span>
              </button>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default Jarvis;
