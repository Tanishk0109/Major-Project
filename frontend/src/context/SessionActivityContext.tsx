import React, { createContext, useContext, useState, useCallback } from 'react';
import { SessionActivity } from '../types';

interface SessionActivityContextValue {
  activities: SessionActivity[];
  addActivity: (activity: Omit<SessionActivity, 'id' | 'timestamp'>) => void;
  clearActivities: () => void;
}

const SessionActivityContext = createContext<SessionActivityContextValue | undefined>(undefined);

export const SessionActivityProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [activities, setActivities] = useState<SessionActivity[]>([]);

  const addActivity = useCallback((item: Omit<SessionActivity, 'id' | 'timestamp'>) => {
    const newActivity: SessionActivity = {
      ...item,
      id: Math.random().toString(36).substring(2, 9),
      timestamp: new Date(),
    };
    setActivities((prev) => [newActivity, ...prev].slice(0, 20)); // Keep latest 20
  }, []);

  const clearActivities = useCallback(() => {
    setActivities([]);
  }, []);

  return (
    <SessionActivityContext.Provider value={{ activities, addActivity, clearActivities }}>
      {children}
    </SessionActivityContext.Provider>
  );
};

export const useSessionActivity = (): SessionActivityContextValue => {
  const context = useContext(SessionActivityContext);
  if (!context) {
    throw new Error('useSessionActivity must be used within a SessionActivityProvider');
  }
  return context;
};
