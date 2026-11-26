import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Shield,
  Wifi,
  Radio,
  Cpu,
  Map,
  Search,
  ChevronLeft,
  ChevronRight,
  Radar,
  Target,
} from 'lucide-react';

const NAV_ITEMS = [
  { path: '/', icon: Wifi, label: 'WiFi Scanner', color: 'text-cyan-400' },
  { path: '/hackrf', icon: Radio, label: 'HackRF SDR', color: 'text-purple-400' },
  { path: '/drone', icon: Cpu, label: 'DroneXtract', color: 'text-blue-400' },
  { path: '/drone-detection', icon: Target, label: 'Drone Detection', color: 'text-emerald-400' },
  { path: '/rf-demo', icon: Radar, label: 'RF Classifier', color: 'text-orange-400' },
  { path: '/map', icon: Map, label: 'Map View', color: 'text-pink-400' },
  { path: '/mac-lookup', icon: Search, label: 'MAC Lookup', color: 'text-yellow-400' },
];

export default function Sidebar() {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  return (
    <aside
      className={`flex flex-col bg-gray-950/80 backdrop-blur-xl border-r border-gray-700/50 transition-all duration-300 ${
        collapsed ? 'w-16' : 'w-56'
      } min-h-screen z-20`}
    >
      {/* Logo */}
      <div className="flex items-center gap-3 px-4 py-5 border-b border-gray-700/50">
        <div className="relative shrink-0">
          <Shield className="w-8 h-8 text-cyan-400" />
          <span className="absolute -top-1 -right-1 w-3 h-3 bg-green-500 rounded-full animate-ping" />
        </div>
        {!collapsed && (
          <div>
            <p className="text-white font-bold text-sm leading-tight">VJTI COE</p>
            <p className="text-gray-400 text-xs">CNDS Platform</p>
          </div>
        )}
      </div>

      {/* Nav items */}
      <nav className="flex-1 py-4 space-y-1 px-2 overflow-hidden">
        {NAV_ITEMS.map(({ path, icon: Icon, label, color }) => {
          const active = location.pathname === path;
          return (
            <button
              key={path}
              onClick={() => navigate(path)}
              title={collapsed ? label : undefined}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-200 group
                ${active
                  ? 'bg-cyan-500/20 border border-cyan-500/40 text-white'
                  : 'text-gray-400 hover:bg-gray-800/60 hover:text-white border border-transparent'
                }`}
            >
              <Icon className={`w-5 h-5 shrink-0 ${active ? 'text-cyan-400' : color} group-hover:scale-110 transition-transform`} />
              {!collapsed && (
                <span className="text-sm font-medium truncate">{label}</span>
              )}
            </button>
          );
        })}
      </nav>

      {/* Collapse toggle */}
      <button
        onClick={() => setCollapsed((c) => !c)}
        className="flex items-center justify-center py-4 border-t border-gray-700/50 text-gray-500 hover:text-white transition-colors"
      >
        {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
      </button>
    </aside>
  );
}
