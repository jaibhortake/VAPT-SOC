import React, { useState } from 'react';
import { Zap, Eye, ChevronLeft } from 'lucide-react';
const BASE_URL = "http://localhost:5000";
function CyAttack({ network, onBack }) {
  const [deauthResult, setDeauthResult] = useState(null);
  const [attacking, setAttacking] = useState(false);

  const handleDeauth = () => {
    const confirmed = window.confirm(
      `Confirm authorized deauthentication of BSSID ${network.BSSID} (${network.SSID || 'Hidden SSID'})?\n` +
      'Only proceed if this target has been classified as a known/suspected drone and you are authorized to test it.'
    );
    if (!confirmed) return;

    setDeauthResult(null);
    setAttacking(true);
    fetch(`${BASE_URL}/deauth`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        bssid: network.BSSID,
        channel: network.CHAN,
        confirmed: true
      })
    })
      .then(res => res.json())
      .then(data => {
        setDeauthResult(data);
        setAttacking(false);
      })
      .catch(err => {
        setDeauthResult({ status: 'error', message: String(err) });
        setAttacking(false);
      });
  };

  const handleEnableMonitor = () => {
    console.log("Enabling monitor mode...");
    fetch(`${BASE_URL}/monitor/enable`, { method: 'POST' })
      .then(res => res.json())
      .then(data => alert(data.message));
  };

  const handleDisableMonitor = () => {
    fetch(`${BASE_URL}/monitor/disable`, { method: 'POST' })
      .then(res => res.json())
      .then(data => alert(data.message));
  };

  const handleStopDeauth = () => {
  fetch(`${BASE_URL}/deauth/stop`, { method: 'POST' })
    .then(res => res.json())
    .then(data => {
      setDeauthResult(data);
      setAttacking(false);
    })
    .catch(err => {
      setDeauthResult({ status: 'error', message: String(err) });
      setAttacking(false);
    });
};

  return (
    <div className="max-w-4xl mx-auto">
      {/* Header */}
      <div className="text-center mb-8">
        <div className="flex items-center justify-center mb-4">
          <Zap className="w-12 h-12 text-red-400 animate-pulse" />
          <h1 className="text-4xl font-bold text-white ml-4">CY_DEAUTH_ATTACK</h1>
        </div>
        <div className="flex items-center justify-center space-x-2 text-amber-400">
          <Eye className="w-5 h-5" />
          <span className="text-sm font-medium">DRONE NETWORK PENETRATION TESTING</span>
        </div>
      </div>

      {/* Target Info */}
      <div className="bg-gray-900/50 backdrop-blur-xl border border-gray-700/50 rounded-2xl p-8 mb-8">
        <h3 className="text-2xl font-bold text-white mb-6 text-center">Target Network</h3>
        <div className="grid md:grid-cols-2 gap-6">
          <div className="space-y-4">
            <div className="flex items-center justify-between p-4 bg-gray-800/50 rounded-lg">
              <span className="text-gray-400">SSID:</span>
              <span className="text-cyan-400 font-medium">{network.SSID || 'Hidden SSID'}</span>
            </div>
            <div className="flex items-center justify-between p-4 bg-gray-800/50 rounded-lg">
              <span className="text-gray-400">BSSID:</span>
              <span className="text-green-400 font-mono">{network.BSSID}</span>
            </div>
            <div className="flex items-center justify-between p-4 bg-gray-800/50 rounded-lg">
              <span className="text-gray-400">Channel:</span>
              <span className="text-purple-400 font-medium">{network.CHAN}</span>
            </div>
          </div>
          <div className="space-y-4">
            <div className="flex items-center justify-between p-4 bg-gray-800/50 rounded-lg">
              <span className="text-gray-400">Signal:</span>
              <span className="text-yellow-400 font-medium">{network.SIGNAL}</span>
            </div>
            <div className="flex items-center justify-between p-4 bg-gray-800/50 rounded-lg">
              <span className="text-gray-400">Frequency:</span>
              <span className="text-blue-400 font-medium">{network.FREQ}</span>
            </div>
            <div className="flex items-center justify-between p-4 bg-gray-800/50 rounded-lg">
              <span className="text-gray-400">Security:</span>
              <span className="text-red-400 font-medium">{network.SECURITY}</span>
            </div>
          </div>
        </div>

        {/* Raw Data Display */}
        <div className="mt-6">
          <h4 className="text-white font-semibold mb-3">Raw Network Data:</h4>
          <pre className="bg-black/50 text-green-400 p-4 rounded-lg text-sm overflow-x-auto font-mono">
{JSON.stringify(network, null, 2)}
          </pre>
        </div>
      </div>

      {/* Control Panel */}
      <div className="bg-gray-900/50 backdrop-blur-xl border border-gray-700/50 rounded-2xl p-8 mb-8">
        <h3 className="text-xl font-bold text-white mb-6 text-center">Monitor Mode Control</h3>
        <div className="flex justify-center space-x-4">
          <button
            onClick={handleEnableMonitor}
            className="px-6 py-3 bg-gradient-to-r from-green-500 to-emerald-600 text-white font-semibold rounded-lg shadow-lg hover:shadow-green-500/25 transition-all duration-300 transform hover:scale-105"
          >
            Enable Monitor Mode
          </button>
          <button
            onClick={handleDisableMonitor}
            className="px-6 py-3 bg-gradient-to-r from-gray-500 to-gray-600 text-white font-semibold rounded-lg shadow-lg hover:shadow-gray-500/25 transition-all duration-300 transform hover:scale-105"
          >
            Disable Monitor Mode
          </button>
        </div>
      </div>

      {/* Attack Panel */}
      <div className="bg-gray-900/50 backdrop-blur-xl border border-red-700/50 rounded-2xl p-8">
        <div className="text-center mb-8">
          <h3 className="text-2xl font-bold text-red-400 mb-2">⚠️ DEAUTH ATTACK PANEL ⚠️</h3>
          <p className="text-gray-400">Authorized penetration testing only</p>
        </div>

        <div className="flex justify-center space-x-6 mb-8">
          {!attacking ? (
            <button
              onClick={handleDeauth}
              disabled={attacking}
              className={`px-8 py-4 bg-gradient-to-r from-red-500 to-red-600 text-white font-bold rounded-lg shadow-lg transition-all duration-300 transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed ${attacking ? 'animate-pulse' : 'hover:shadow-red-500/25'}`}
            >
              <div className="flex items-center space-x-3">
                <Zap className={`w-5 h-5`} />
                <span>LAUNCH DEAUTH</span>
              </div>
            </button>
          ) : (
            <button
              onClick={handleStopDeauth}
              className="px-8 py-4 bg-gradient-to-r from-yellow-500 to-yellow-600 text-white font-bold rounded-lg shadow-lg transition-all duration-300 transform hover:scale-105"
            >
              <div className="flex items-center space-x-3">
                <Zap className="w-5 h-5 animate-spin" />
                <span>STOP DEAUTH</span>
              </div>
            </button>
          )}
          <button
            onClick={onBack}
            disabled={attacking}
            className="px-8 py-4 bg-gradient-to-r from-gray-600 to-gray-700 text-white font-semibold rounded-lg shadow-lg hover:shadow-gray-500/25 transition-all duration-300 transform hover:scale-105 disabled:opacity-50"
          >
            <div className="flex items-center space-x-3">
              <ChevronLeft className="w-5 h-5" />
              <span>Back to Scanner</span>
            </div>
          </button>
        </div>
      
        {attacking && (
          <div className="text-center py-6">
            <div className="inline-flex items-center space-x-2 mb-4">
              <div className="w-3 h-3 bg-red-400 rounded-full animate-bounce"></div>
              <div className="w-3 h-3 bg-red-400 rounded-full animate-bounce delay-100"></div>
              <div className="w-3 h-3 bg-red-400 rounded-full animate-bounce delay-200"></div>
            </div>
            <p className="text-red-400 font-bold text-lg">DEAUTH ATTACK IN PROGRESS</p>
            <p className="text-gray-400 text-sm mt-2">Sending deauthentication packets...</p>
          </div>
        )}

        {deauthResult && (
          <div className="mt-8">
            <h4 className="text-white font-semibold mb-4 text-center">Attack Results:</h4>
            <div className="bg-black/50 border border-gray-700 rounded-lg p-6">
              <pre className="text-green-400 text-sm font-mono whitespace-pre-wrap">
                {deauthResult.output || deauthResult.message}
              </pre>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default CyAttack;
