import React, { useEffect, useState } from 'react';
import { Radio, Zap, ZapOff, Play, Square, Settings, Wifi, WifiOff, ChevronLeft, Signal, Brain } from 'lucide-react';
import { hackrfAPI } from '../Services/Operations/apis.jsx';

const API = "http://localhost:5000";

function HackrfControlPanel({ onBack }) {
  const [devices, setDevices] = useState([]);
  const [selectedDevice, setSelectedDevice] = useState('');
  const [transmitting, setTransmitting] = useState(false);
  const [receiving, setReceiving] = useState(false);
  const [freq, setFreq] = useState(2400000000);
  const [rate, setRate] = useState(2000000);
  const [gain, setGain] = useState(20);
  const [connectionStatus, setConnectionStatus] = useState('disconnected');

  const openRfDemo = () => {
    window.open('/rf-demo', '_blank');
  };

  useEffect(() => {
    // Simulate checking connection status
    const checkConnection = () => {
      if (selectedDevice) {
        setConnectionStatus('connected');
      } else {
        setConnectionStatus('disconnected');
      }
    };
    checkConnection();
  }, [selectedDevice]);

  useEffect(() => {
  console.log("Fetching devices from backend...");
  hackrfAPI.devices()
    .then(data => setDevices(data.devices || []))
    .catch(() => setDevices([]));
}, []);

  console.log("Devices fetched:", devices);
  const formatFrequency = (freq) => {
    if (freq >= 1e9) return `${(freq / 1e9).toFixed(3)} GHz`;
    if (freq >= 1e6) return `${(freq / 1e6).toFixed(3)} MHz`;
    if (freq >= 1e3) return `${(freq / 1e3).toFixed(3)} kHz`;
    return `${freq} Hz`;
  };

  const formatSampleRate = (rate) => {
    if (rate >= 1e6) return `${(rate / 1e6).toFixed(1)} Msps`;
    if (rate >= 1e3) return `${(rate / 1e3).toFixed(1)} ksps`;
    return `${rate} sps`;
  };

 // ...existing code...

const startTX = async () => {
  setTransmitting(true);
  try {
    const data = await hackrfAPI.txStart({
      serial: selectedDevice,
      freq,
      rate,
      gain,
      file: "tx1.iq"
    });
    if (data.status === "success") {
      alert("✅ TX Started Successfully");
    } else {
      alert("❌ TX Failed: " + data.message);
      setTransmitting(false);
    }
  } catch (err) {
    alert("❌ TX Error: " + err.message);
    setTransmitting(false);
  }
};

const stopTX = async () => {
  try {
    const data = await hackrfAPI.txStop({ serial: selectedDevice });
    alert(data.status === "success" ? "🛑 TX Stopped" : "❌ Stop TX Failed: " + data.message);
  } catch (err) {
    alert("❌ Stop TX Error: " + err.message);
  }
  setTransmitting(false);
};

const startRX = async () => {
  setReceiving(true);
  try {
    const data = await hackrfAPI.rxStart({
      serial: selectedDevice,
      freq,
      rate,
      gain,
      file: "rx1.iq"
    });
    console.log("RX Start Response:")
    console.log(data);
    if (data.status === "success") {
      alert("✅ RX Started Successfully");
    } else {
      alert("❌ RX Failed: " + data.message);
      setReceiving(false);
    }
  } catch (err) {
    alert("❌ RX Error: " + err.message);
    setReceiving(false);
  }
};

const stopRX = async () => {
  try {
    const data = await hackrfAPI.rxStop({ serial: selectedDevice });
    console.log("RX Stop Response:", data);
    console.log("RX Stop Response Status:", data.status);
    console.log("RX Stop Response Message:", data.message);
    console.log("RX Stop Response Serial:", data.serial);
    console.log("RX Stop Response File:", data.file);
    console.log("RX Stop Response Rate:", data.rate);
    console.log("RX Stop Response Gain:", data.gain);
    console.log("RX Stop Response Frequency:", data.frequency);
    alert(data.status === "success" ? "🛑 RX Stopped" : "❌ Stop RX Failed: " + data.message);
  } catch (err) {
    alert("❌ Stop RX Error: " + err.message);
  }
  setReceiving(false);
};

const transmitAudio = async () => {
  setTransmitting(true);
  try {
    const data = await hackrfAPI.transmitAudio({
      serial: selectedDevice,
      frequency: freq,
    });
    if (data.status === "success") {
      alert("🎵 Audio transmission completed!");
    } else {
      alert("❌ Audio TX Failed: " + data.message);
    }
  } catch (err) {
    alert("❌ Audio TX Error: " + err.message);
  }
  setTransmitting(false);
};

// ...rest of your component...

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-slate-800 p-6">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <button 
            onClick={onBack}
            className="flex items-center gap-2 px-4 py-2 bg-slate-700 hover:bg-slate-600 rounded-lg text-slate-200 transition-all duration-200 hover:scale-105"
          >
            <ChevronLeft size={20} />
            Back
          </button>
          
          <div className="flex items-center gap-3">
            <Radio className="text-blue-400" size={32} />
            <h1 className="text-3xl font-bold text-white">HackRF Control Panel</h1>
          </div>
          
          <div className={`flex items-center gap-2 px-4 py-2 rounded-lg ${
            connectionStatus === 'connected' 
              ? 'bg-green-900 text-green-300' 
              : 'bg-red-900 text-red-300'
          }`}>
            {connectionStatus === 'connected' ? <Wifi size={20} /> : <WifiOff size={20} />}
            {connectionStatus === 'connected' ? 'Connected' : 'Disconnected'}
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Device Selection */}
          <div className="lg:col-span-1">
            <div className="bg-slate-800/50 backdrop-blur-sm border border-slate-700 rounded-xl p-6">
              <h2 className="text-xl font-semibold text-white mb-4 flex items-center gap-2">
                <Settings className="text-blue-400" size={24} />
                Device Configuration
              </h2>
              
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">
                    Select HackRF Device
                  </label>
                  <select 
                    value={selectedDevice}
                    onChange={e => setSelectedDevice(e.target.value)}
                    className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:ring-2 focus:ring-blue-400 focus:border-transparent"
                  >
                    <option value="">-- Choose a device --</option>
                    {devices.map((dev, idx) => (
                      <option key={idx} value={dev}>{dev}</option>
                    ))}
                  </select>
                </div>

                {selectedDevice && (
                  <div className="p-3 bg-slate-700/50 rounded-lg border border-slate-600">
                    <div className="flex items-center gap-2 text-green-400 mb-2">
                      <Signal size={16} />
                      <span className="text-sm font-medium">Device Status</span>
                    </div>
                    <div className="text-xs text-slate-300">
                      Serial: {selectedDevice.split('#')[1] || 'Unknown'}
                    </div>
                    <div className="text-xs text-slate-300">
                      Status: Ready
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* RF Parameters */}
          <div className="lg:col-span-2">
            <div className="bg-slate-800/50 backdrop-blur-sm border border-slate-700 rounded-xl p-6">
              <h2 className="text-xl font-semibold text-white mb-4 flex items-center gap-2">
                <Zap className="text-yellow-400" size={24} />
                RF Parameters
              </h2>
              
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">
                    Frequency
                  </label>
                  <input 
                    type="number"
                    value={freq}
                    onChange={e => setFreq(Number(e.target.value))}
                    className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:ring-2 focus:ring-blue-400 focus:border-transparent"
                    placeholder="Hz"
                  />
                  <div className="text-xs text-blue-400 mt-1">
                    {formatFrequency(freq)}
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">
                    Sample Rate
                  </label>
                  <input 
                    type="number"
                    value={rate}
                    onChange={e => setRate(Number(e.target.value))}
                    className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:ring-2 focus:ring-blue-400 focus:border-transparent"
                    placeholder="sps"
                  />
                  <div className="text-xs text-blue-400 mt-1">
                    {formatSampleRate(rate)}
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">
                    Gain (dB)
                  </label>
                  <input 
                    type="range"
                    min="0"
                    max="47"
                    value={gain}
                    onChange={e => setGain(Number(e.target.value))}
                    className="w-full h-2 bg-slate-700 rounded-lg appearance-none cursor-pointer slider"
                  />
                  <div className="flex justify-between text-xs text-slate-400 mt-1">
                    <span>0 dB</span>
                    <span className="text-blue-400 font-medium">{gain} dB</span>
                    <span>47 dB</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Control Buttons */}
        <div className="mt-6 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* TX Controls */}
          <div className="bg-slate-800/50 backdrop-blur-sm border border-slate-700 rounded-xl p-6">
            <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <Zap className="text-red-400" size={20} />
              Transmission
            </h3>
            <div className="space-y-3">
              <button
                onClick={startTX}
                disabled={!selectedDevice || transmitting}
                className={`w-full px-4 py-3 rounded-lg font-medium transition-all duration-200 flex items-center justify-center gap-2 ${
                  transmitting
                    ? 'bg-red-600 text-white cursor-not-allowed'
                    : 'bg-red-500 hover:bg-red-600 text-white hover:scale-105 shadow-lg'
                } disabled:opacity-50 disabled:cursor-not-allowed`}
              >
                <Play size={18} />
                {transmitting ? 'Transmitting...' : 'Start TX'}
              </button>
              
              <button
                onClick={stopTX}
                disabled={!selectedDevice || !transmitting}
                className="w-full px-4 py-3 bg-slate-600 hover:bg-slate-500 text-white rounded-lg font-medium transition-all duration-200 flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed hover:scale-105"
              >
                <Square size={18} />
                Stop TX
              </button>
            </div>
          </div>

          {/* RX Controls */}
          <div className="bg-slate-800/50 backdrop-blur-sm border border-slate-700 rounded-xl p-6">
            <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <Radio className="text-green-400" size={20} />
              Reception
            </h3>
            <div className="space-y-3">
              <button
                onClick={startRX}
                disabled={!selectedDevice || receiving}
                className={`w-full px-4 py-3 rounded-lg font-medium transition-all duration-200 flex items-center justify-center gap-2 ${
                  receiving
                    ? 'bg-green-600 text-white cursor-not-allowed'
                    : 'bg-green-500 hover:bg-green-600 text-white hover:scale-105 shadow-lg'
                } disabled:opacity-50 disabled:cursor-not-allowed`}
              >
                <Play size={18} />
                {receiving ? 'Receiving...' : 'Start RX'}
              </button>
              
              <button
                onClick={stopRX}
                disabled={!selectedDevice || !receiving}
                className="w-full px-4 py-3 bg-slate-600 hover:bg-slate-500 text-white rounded-lg font-medium transition-all duration-200 flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed hover:scale-105"
              >
                <Square size={18} />
                Stop RX
              </button>
            </div>
          </div>

          {/* Audio Transmission */}
          <div className="bg-slate-800/50 backdrop-blur-sm border border-slate-700 rounded-xl p-6">
            <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <Radio className="text-purple-400" size={20} />
              Audio TX
            </h3>
            <button
              onClick={transmitAudio}
              disabled={!selectedDevice || transmitting}
              className={`w-full px-4 py-3 rounded-lg font-medium transition-all duration-200 flex items-center justify-center gap-2 ${
                transmitting
                  ? 'bg-purple-600 text-white cursor-not-allowed animate-pulse'
                  : 'bg-purple-500 hover:bg-purple-600 text-white hover:scale-105 shadow-lg'
              } disabled:opacity-50 disabled:cursor-not-allowed`}
            >
              <Zap size={18} />
              {transmitting ? 'Transmitting Audio...' : 'Transmit Audio'}
            </button>
            
            {transmitting && (
              <div className="mt-3 text-center">
                <div className="text-sm text-purple-300">🎵 Broadcasting at {formatFrequency(freq)}</div>
              </div>
            )}
          </div>

          {/* RF Classifier Demo */}
          <div className="bg-slate-800/50 backdrop-blur-sm border border-slate-700 rounded-xl p-6">
            <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <Brain className="text-indigo-400" size={20} />
              RF Classifier
            </h3>
            <button
              onClick={openRfDemo}
              className="w-full px-4 py-3 bg-gradient-to-r from-indigo-500 to-purple-600 hover:from-indigo-600 hover:to-purple-700 text-white rounded-lg font-medium transition-all duration-200 flex items-center justify-center gap-2 hover:scale-105 shadow-lg"
            >
              <Brain size={18} />
              Open RF Classifier Demo
            </button>
            
            <div className="mt-3 text-center">
              <div className="text-sm text-indigo-300">🧠 AI-powered signal analysis</div>
            </div>
          </div>
        </div>

        {/* Status Bar */}
        <div className="mt-6 bg-slate-800/50 backdrop-blur-sm border border-slate-700 rounded-xl p-4">
          <div className="flex items-center justify-between text-sm">
            <div className="flex items-center gap-4">
              <span className="text-slate-400">Status:</span>
              <span className={`flex items-center gap-2 ${
                selectedDevice ? 'text-green-400' : 'text-red-400'
              }`}>
                {selectedDevice ? '● Ready' : '● No Device Selected'}
              </span>
            </div>
            
            <div className="flex items-center gap-6 text-slate-400">
              <span>Freq: {formatFrequency(freq)}</span>
              <span>Rate: {formatSampleRate(rate)}</span>
              <span>Gain: {gain} dB</span>
            </div>
          </div>
        </div>
      </div>

      <style jsx>{`
        .slider::-webkit-slider-thumb {
          appearance: none;
          height: 20px;
          width: 20px;
          border-radius: 50%;
          background: #3b82f6;
          cursor: pointer;
          border: 2px solid #1e293b;
        }
        
        .slider::-moz-range-thumb {
          height: 20px;
          width: 20px;
          border-radius: 50%;
          background: #3b82f6;
          cursor: pointer;
          border: 2px solid #1e293b;
        }
      `}</style>
    </div>
  );
}

export default HackrfControlPanel;
